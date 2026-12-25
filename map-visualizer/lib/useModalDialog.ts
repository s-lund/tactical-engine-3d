import { useEffect, type RefObject } from "react";

/**
 * Show a native modal while `open`, then hand DOM focus back to whatever held it.
 *
 * React removes a finished `<dialog>` from the document without closing it, so
 * the browser drops focus on `<body>` instead of restoring it. A keyboard
 * player answering a combat decision would lose the battle map and have to Tab
 * back to it for every prompt.
 */
export function useModalDialog(dialog: RefObject<HTMLDialogElement | null>, open = true): void {
  useEffect(() => {
    const element = dialog.current;
    if (!open || !element) return;
    const opener = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    if (!element.open) element.showModal();
    return () => {
      element.close();
      if (opener?.isConnected) opener.focus({ preventScroll: true });
    };
  }, [dialog, open]);
}
