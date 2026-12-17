import Link from "next/link";
import { Hero } from "@/components/hero";
import { ThemeToggle } from "@/components/theme-toggle";

const REPO = "https://github.com/ClawBio/ClawBio";

const paths = [
  {
    title: "Learn by building",
    body: "Write a small skill from an empty folder, run it on demo data and see its report.",
    href: `${REPO}/blob/main/docs/tutorial-first-skill.ipynb`,
    link: "First-skill tutorial",
  },
  {
    title: "Change a skill safely",
    body: "The steps a skill goes through from draft to release, and what reviewers check.",
    href: `${REPO}/blob/main/docs/skill-lifecycle.md`,
    link: "Skill lifecycle",
  },
  {
    title: "Look up the contract",
    body: "What every skill must accept and return, so agents can call any of them the same way.",
    href: `${REPO}/blob/main/docs/skill-action-contract.md`,
    link: "Skill action contract",
  },
  {
    title: "Understand the design",
    body: "How the library fits together, and why results stay local and reproducible.",
    href: `${REPO}/blob/main/docs/architecture.md`,
    link: "Architecture",
  },
];

export default function Home() {
  return (
    <>
      <header className="bg-background/80 sticky top-0 z-10 border-b backdrop-blur">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-6">
          <Link href="/" className="font-mono text-sm font-semibold">
            clawbio<span className="text-primary">/docs</span>
          </Link>
          <nav className="flex items-center gap-4 text-sm">
            <a
              href={REPO}
              className="text-muted-foreground hover:text-foreground hidden sm:inline"
            >
              GitHub
            </a>
            <ThemeToggle />
          </nav>
        </div>
      </header>
      <main className="flex-1">
        <Hero />
        <section className="mx-auto max-w-6xl px-6 py-16 md:py-24">
          <h2 className="text-2xl font-semibold tracking-tight">Where to start</h2>
          <p className="text-muted-foreground mt-2 max-w-2xl">
            Pick the page that matches what you need to do today.
          </p>
          <div className="mt-8 grid gap-x-10 gap-y-8 sm:grid-cols-2">
            {paths.map((path) => (
              <div key={path.title} className="border-t pt-5">
                <h3 className="font-medium">{path.title}</h3>
                <p className="text-muted-foreground mt-1 text-sm">{path.body}</p>
                <a
                  href={path.href}
                  className="text-primary mt-3 inline-block text-sm font-medium underline-offset-4 hover:underline"
                >
                  {path.link}
                </a>
              </div>
            ))}
          </div>
        </section>
      </main>
    </>
  );
}
