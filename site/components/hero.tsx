"use client";

import { useRef } from "react";

import { SequenceWall } from "@/components/sequence-wall";

const REPO = "https://github.com/ClawBio/ClawBio";

export const Hero = () => {
  const text = useRef<HTMLDivElement>(null);

  return (
    <section className="relative isolate flex min-h-[760px] items-center overflow-hidden border-b md:min-h-[720px]">
      <SequenceWall
        clear={text}
        clearPadding={20}
        className="absolute inset-0 -z-10"
      />
      <div className="relative mx-auto w-full max-w-2xl px-6 py-36 text-center md:py-24">
        <div ref={text}>
          <h1 className="text-4xl font-semibold tracking-tight text-balance sm:text-5xl">
            How ClawBio skills are built and kept working
          </h1>
          <p className="text-muted-foreground mx-auto mt-5 max-w-xl text-lg text-pretty">
            ClawBio is a bioinformatics skill library that any agent can call.
            These docs explain how each skill is written, tested and reviewed,
            so developers, researchers, clinicians and agents can all help
            maintain it.
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <a
              href={`${REPO}/blob/main/docs/tutorial-first-skill.ipynb`}
              className="bg-primary text-primary-foreground focus-visible:ring-ring inline-flex h-10 items-center rounded-md px-5 text-sm font-medium transition-opacity hover:opacity-90 focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:outline-none"
            >
              Build your first skill
            </a>
            <a
              href={`${REPO}/blob/main/CONTRIBUTING.md`}
              className="bg-background focus-visible:ring-ring hover:bg-secondary inline-flex h-10 items-center rounded-md border px-5 text-sm font-medium transition-colors focus-visible:ring-2 focus-visible:ring-offset-2 focus-visible:outline-none"
            >
              Read the contributing guide
            </a>
          </div>
        </div>
      </div>
    </section>
  );
};
