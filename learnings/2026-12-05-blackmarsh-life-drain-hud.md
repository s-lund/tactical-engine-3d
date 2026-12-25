# Life Drain guidance uses persisted state

The campaign's party projection already included a `dead` field on each
unit. The visualizer's TypeScript interface omitted that field, which
initially caused the new recovery guidance to fail its strict type check.
Use the existing wire field to limit recovery instructions to surviving
heroes. The browser check confirmed guidance disappears after the ordinary
Long Rest restores the maximum.
