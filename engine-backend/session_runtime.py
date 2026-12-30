"""Per-tab live state and replay-safe HTTP mutations; persistence remains shared.

Clients without a session header retain the direct-call/demo compatibility API.
The visualizer always supplies a tab session. Restarting the process discards
live arenas; durable recovery uses the existing exploration checkpoints.
"""
from __future__ import annotations

import asyncio
from fast_copy import deepcopy
from collections import OrderedDict
from contextvars import ContextVar
from dataclasses import dataclass, field
import hashlib
import json
from threading import RLock
from uuid import UUID, uuid4

from starlette.responses import JSONResponse

from game import GameSession


@dataclass
class Runtime:
    session: GameSession = field(default_factory=GameSession)
    world_session: object | None = None
    campaign_session: object | None = None
    active_save_id: str | None = None
    active_scenario_id: str | None = None
    _action_lock: object = field(default_factory=RLock)
    revision: int = 0
    incarnation: str = field(default_factory=lambda: str(uuid4()))
    responses: OrderedDict = field(default_factory=OrderedDict)
    acknowledgments: OrderedDict = field(default_factory=OrderedDict)


_current: ContextVar[Runtime | None] = ContextVar('game_runtime', default=None)


def current_runtime():
    runtime = _current.get()
    if runtime is not None:
        return runtime
    # Existing Python integrations/tests use main's default arena directly.
    import main
    return main


def _campaign_combat_instance_id(path: str) -> str | None:
    if path.startswith('/campaigns/') and path.endswith('/combat'):
        instance_id = path[len('/campaigns/'):-len('/combat')]
        if instance_id and '/' not in instance_id:
            return instance_id
    return None


def _animation_game(runtime: Runtime, campaign_combat: bool, instance_id: str | None = None):
    if campaign_combat:
        campaign = runtime.campaign_session
        if campaign is None:
            return None
        if instance_id is not None and getattr(campaign, 'instance_id', None) != instance_id:
            return None
        arc_ctx = getattr(campaign, '_arc_combat', None)
        return arc_ctx.game if arc_ctx is not None else campaign._work.game
    return runtime.world_session.game if runtime.world_session else runtime.session


class SessionMiddleware:
    def __init__(self, app):
        self.app = app
        self.sessions: dict[str, Runtime] = {}
        # Shared character/party commits must also serialize across tab sessions.
        self.gate = asyncio.Lock()

    async def __call__(self, scope, receive, send):
        if scope['type'] != 'http' or _current.get() is not None:
            return await self.app(scope, receive, send)
        headers = dict(scope.get('headers', []))
        session_id = headers.get(b'x-game-session', b'').decode('ascii', errors='replace')
        if scope['method'] == 'OPTIONS':
            return await self.app(scope, receive, send)
        if not session_id:
            async with self.gate:
                return await self.app(scope, receive, send)
        try:
            UUID(session_id)
        except ValueError:
            return await JSONResponse({'detail': 'Invalid game session.'}, 400)(scope, receive, send)
        async with self.gate:
            if session_id not in self.sessions:
                self.sessions[session_id] = Runtime()
            runtime = self.sessions[session_id]
            token = _current.set(runtime)
            try:
                await self._request(runtime, scope, receive, send, headers)
            finally:
                _current.reset(token)

    async def _request(self, runtime, scope, receive, send, headers):
        mutation = (scope['method'] not in {'GET', 'HEAD', 'OPTIONS'}
                    and scope['path'] != '/characters/preview')
        body = b''
        if mutation:
            while True:
                event = await receive()
                if event['type'] == 'http.disconnect':
                    return
                body += event.get('body', b'')
                if not event.get('more_body', False):
                    break
        request_id = headers.get(b'x-request-id', b'').decode()
        fingerprint = hashlib.sha256(scope['method'].encode() + scope['path'].encode()
            + scope.get('query_string', b'') + body).hexdigest()
        expected = headers.get(b'if-match', b'').decode()
        incarnation = headers.get(b'x-game-incarnation', b'').decode()
        acknowledgment = None
        try:
            raw_payload = json.loads(body) if body else {}
            payload = raw_payload if isinstance(raw_payload, dict) else {}
            action = payload.get('action')
            kind = action.get('type') if isinstance(action, dict) else None
        except ValueError:
            payload, kind = {}, None
        campaign_combat_id = _campaign_combat_instance_id(scope['path'])
        campaign_combat = campaign_combat_id is not None
        if (scope['path'] == '/game/action' or campaign_combat) and kind in {'settle_move', 'settle_combat'}:
            acknowledgment = (expected, fingerprint)

        async def error(detail, status=409):
            await JSONResponse({'detail': detail}, status, headers={
                'X-State-Revision': str(runtime.revision),
                'X-Game-Incarnation': runtime.incarnation,
            })(scope, receive, send)

        if mutation:
            if not request_id:
                return await error('A request identifier is required.', 400)
            if incarnation != runtime.incarnation:
                return await error('The engine restarted. Load your last exploration checkpoint to continue.')
            cached = runtime.responses.get(request_id)
            if cached:
                if cached[0] != fingerprint:
                    return await error('This request identifier was already used for a different action.')
                for message in cached[1]:
                    await send(message)
                return
            if acknowledgment in runtime.acknowledgments:
                for message in runtime.acknowledgments[acknowledgment]:
                    await send(message)
                return
            if expected != str(runtime.revision):
                return await error('The game changed. Refresh its state before trying again.')
            if scope['path'] == '/game/action' or campaign_combat:
                if kind in {'settle_move', 'settle_combat', 'cancel_move'}:
                    game = _animation_game(runtime, campaign_combat, instance_id=campaign_combat_id)
                    if game is None:
                        return await error('No active combat animation. Refresh the game state.')
                    pending = game._pending
                    playback_id = payload.get('playback_id')
                    if (pending is None or isinstance(playback_id, bool)
                            or playback_id != pending.id
                            or payload.get('playback_epoch') != game._playback_epoch):
                        return await error('That animation has already ended. Refresh the game state.')

        delivered = False

        async def replay_receive():
            nonlocal delivered
            if mutation and not delivered:
                delivered = True
                return {'type': 'http.request', 'body': body, 'more_body': False}
            return await receive()

        messages = []
        status = 500

        async def capture(message):
            nonlocal status
            if message['type'] == 'http.response.start':
                status = message['status']
                response_headers = list(message.get('headers', []))
                response_headers += [(b'x-state-revision', str(runtime.revision if status < 400 else previous).encode()),
                                     (b'x-game-incarnation', runtime.incarnation.encode())]
                message = {**message, 'headers': response_headers}
            messages.append(message)

        previous = runtime.revision
        snapshot = None
        campaign_before = runtime.campaign_session
        # Campaign transactions replace immutable Work/record owners. Keep
        # references, never deepcopy their RLock or live decision closures.
        campaign_snapshot = ((campaign_before._work, campaign_before._record, campaign_before._pending_check,
                              getattr(campaign_before,'_pending_object_round',None),
                              getattr(campaign_before,'_object_round_finish_mutate',None))
                             if mutation and campaign_before is not None else None)

        campaign_attrs_before = ({name: getattr(campaign_before, name)
            for name in ('_arc_combat', '_player_notes') if hasattr(campaign_before, name)}
            if mutation and campaign_before is not None else {})

        manual_before = ({name: deepcopy(getattr(campaign_before,name))
            for name in ('_manual_origin','_manual_events') if hasattr(campaign_before,name)}
            if mutation and campaign_before is not None else {})

        def restore_campaign():
            runtime.campaign_session = campaign_before
            if (campaign_snapshot is not None
                    and campaign_before._record.revision == campaign_snapshot[1].revision):
                # Pending checks and live regional arenas are live-only mutations;
                # restore them if the outgoing response failed before any durable campaign commit.
                (campaign_before._work, campaign_before._record, campaign_before._pending_check,
                 campaign_before._pending_object_round, campaign_before._object_round_finish_mutate) = campaign_snapshot
                for name in ('_arc_combat', '_player_notes'):
                    if name in campaign_attrs_before:
                        setattr(campaign_before, name, campaign_attrs_before[name])
                    elif hasattr(campaign_before, name):
                        delattr(campaign_before, name)
                for name in ('_manual_origin','_manual_events'):
                    if name in manual_before:
                        setattr(campaign_before,name,manual_before[name])
                    elif hasattr(campaign_before,name):
                        delattr(campaign_before,name)
        if mutation:
            if scope['path'].startswith('/campaigns'):
                # Campaign routes never mutate runtime.session or runtime.world_session in-place;
                # preserving references avoids deepcopying an idle GameSession arena on every request.
                snapshot = (runtime.session, runtime.world_session, runtime.active_save_id, runtime.active_scenario_id)
            else:
                snapshot = deepcopy((runtime.session, runtime.world_session, runtime.active_save_id, runtime.active_scenario_id))
            runtime.revision += 1
        try:
            await self.app(scope, replay_receive, capture)
        except BaseException:
            runtime.revision = previous
            if snapshot is not None:
                runtime.session, runtime.world_session, runtime.active_save_id, runtime.active_scenario_id = snapshot
                restore_campaign()
            raise
        if status >= 400:
            runtime.revision = previous
            if snapshot is not None:
                runtime.session, runtime.world_session, runtime.active_save_id, runtime.active_scenario_id = snapshot
                restore_campaign()
        elif mutation:
            runtime.responses[request_id] = (fingerprint, messages)
            if len(runtime.responses) > 64:
                runtime.responses.popitem(last=False)
            if acknowledgment is not None:
                runtime.acknowledgments[acknowledgment] = messages
                if len(runtime.acknowledgments) > 64:
                    runtime.acknowledgments.popitem(last=False)
        for message in messages:
            await send(message)
