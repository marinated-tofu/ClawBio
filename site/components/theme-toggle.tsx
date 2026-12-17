"use client";

import { Moon, Sun } from "lucide-react";

/** Switches the `.dark` class on <html> and remembers the choice. */
export const ThemeToggle = () => {
  const toggle = () => {
    const dark = document.documentElement.classList.toggle("dark");
    try {
      localStorage.setItem("theme", dark ? "dark" : "light");
    } catch {}
  };
  return (
    <button
      type="button"
      onClick={toggle}
      aria-label="Switch light or dark mode"
      className="text-muted-foreground hover:text-foreground focus-visible:ring-ring inline-flex size-9 items-center justify-center rounded-md border bg-background transition-colors focus-visible:ring-2 focus-visible:outline-none"
    >
      <Sun className="hidden size-4 dark:block" />
      <Moon className="size-4 dark:hidden" />
    </button>
  );
};
