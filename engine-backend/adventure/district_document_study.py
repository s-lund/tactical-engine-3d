"""Bounded explicit document study through actual native transaction services.

User-approved portable study: selected living visual reader is the actual bound
ledger carrier; quiet exploration, full owned light and ten rounds. Reading and
redisplay remain presentation only. Existing timing/eligibility; see NOTICE.
"""
from adventure import candidate_v8 as c8
from adventure import district_services as services
from adventure.district_timed_light import elapse_owned_light


class DistrictDocumentStudyMixin:
    def document_available(self, document_id, state):
        doc = self.documents.get(document_id)
        if not super().document_available(document_id, state):
            return False
        source_id = getattr(doc, 'source', None)
        if source_id is None:
            return True
        definition, source = self.item_sources.get(source_id), state.sources.get(source_id)
        if definition is None or source is None:
            return False
        if source.status == 'carried':
            return source.carrier in state.party.records and source.carrier in state.party.units
        return source.status == 'available' and definition.location == state.location == doc.location

    def _study_context(self, document_id, state, hero, *, after_time=False):
        from adventure.district import IntentError

        self._exploring(state)
        doc = self.documents.get(document_id)
        if not isinstance(doc, c8.Document) or doc.study is None or doc.source is None:
            raise IntentError('source_bound_document_study_required')
        owner = self.program.owner.get(doc.id)
        if (not self._is_v8_owned(doc.id) or self.program.owner.get(doc.source) != owner
                or self.program.owner.get(doc.study.fact) != owner):
            raise IntentError('owned_document_study_required')
        definition = self.item_sources.get(doc.source)
        item = self.items.get(definition.item) if definition is not None else None
        if (item is None or getattr(item, 'document', None) != doc.id
                or self.program.owner.get(item.id) != owner):
            raise IntentError('bound_item_document_identity_required')
        if hero not in state.party.records or not services.eligible(state, hero, visual=True):
            raise IntentError('living_visual_reader_required')
        source = state.sources.get(doc.source)
        if source is None or source.status != 'carried' or source.carrier != hero:
            raise IntentError('selected_reader_must_carry_bound_document')
        if doc.study.fact in state.facts:
            raise IntentError('document_method_already_learned')
        if not after_time:
            if not self.document_available(document_id, state):
                raise IntentError('document_unavailable')
            if not services.has_light(state, doc.study.duration_rounds):
                raise IntentError('insufficient_carried_light')
        return doc

    def study_document(self, document_id, hero, *, expected_revision):
        def mutate(work):
            doc = self._study_context(document_id, work.state, hero)
            elapse_owned_light(work.state, doc.study.duration_rounds, work.rng, program=self.program, work=work,
                after_interval=lambda: self._study_context(document_id, work.state, hero, after_time=True))
            # Exact full-duration fuel may expire at completion. Recheck actual
            # reader/carrier/quiet ownership without charging another interval.
            self._study_context(document_id, work.state, hero, after_time=True)
            work.state.facts.add(doc.study.fact)
            work.state.messages.extend(message.text for message in doc.study.messages
                if self._condition(message.when, work.state, work=work))
        return self._transaction(expected_revision, mutate, optional=True)

    def _effects(self, work, result, hero):
        super()._effects(work, result, hero)
        document_id = work.state.open_document
        doc = self.documents.get(document_id) if document_id is not None else None
        if (getattr(doc, 'source', None) is not None
                and not self.document_available(document_id, work.state)):
            work.state.open_document = None

    def _view(self, state, game=None):
        result = super()._view(state, game)
        doc = self.documents.get(state.open_document)
        if (getattr(doc, 'source', None) is not None
                and not self.document_available(doc.id, state)):
            result.document = None
        return result
