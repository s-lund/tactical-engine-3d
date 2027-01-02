"use client";

interface StartupCreditsProps {
  onContinue: () => void;
  ready: boolean;
}

const REQUIRED_NOTICE =
  "This work includes material from the System Reference Document 5.2.1 (“SRD 5.2.1”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2.1 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.";

// Word for word the Blackmarsh paragraph of NOTICE.
const BLACKMARSH_NOTICE =
  "This work includes material adapted from “Blackmarsh” (Version 11), © 2011 Robert S. Conley, Bat in the Attic Games, available at https://www.batintheattic.com/blackmarsh.php. Blackmarsh is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode. Changes were made: the text was rewritten and expanded, the maps were redrawn, and the rules content was replaced. This work is not affiliated with or endorsed by Robert S. Conley or Bat in the Attic Games.";

export function StartupCredits({ onContinue, ready }: StartupCreditsProps) {
  return (
    <main className="flex h-full overflow-y-auto p-6">
      <section
        aria-labelledby="startup-credits-title"
        className="m-auto w-full max-w-2xl rounded border border-zinc-700 bg-zinc-900/95 p-6 shadow-2xl shadow-black/40 sm:p-8"
      >
        <h1
          id="startup-credits-title"
          className="text-xl font-semibold tracking-tight text-zinc-100"
        >
          Credits
        </h1>
        <p className="mt-4 break-words text-sm leading-6 text-zinc-300">
          {REQUIRED_NOTICE}
        </p>
        <p className="mt-4 break-words text-sm leading-6 text-zinc-300">
          {BLACKMARSH_NOTICE}
        </p>
        <button
          type="button"
          disabled={!ready}
          autoFocus
          onClick={onContinue}
          className="mt-6 rounded border border-zinc-500 bg-zinc-800 px-4 py-2 text-sm font-medium text-zinc-100 hover:bg-zinc-700 focus:outline-none focus:ring-2 focus:ring-zinc-300 focus:ring-offset-2 focus:ring-offset-zinc-900"
        >
          Continue
        </button>
      </section>
    </main>
  );
}
