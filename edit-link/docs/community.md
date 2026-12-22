---
url: https://clawbio.ai/ClawBio/edit-link/docs/community.md
description: >-
  ClawBio is an open project. Start here to contribute, report a vulnerability
  or follow releases.
---

# Every rex here is a person

Together they built ClawBio. Say hello on Slack, meet us at a hackathon, or hatch your own and commit to join them.

[Join the Slack](https://clawbio.ai/join/slack/){.md-button .md-button--primary}
[Hatch your rex](#hatch){.md-button}

* **12** events in 2026
* **8** of them hackathons
* **5** cities
* **{{ n.contributors }}** contributors
* **{{ n.skills }}** skills in the library
  {.cb-numbers}

## One year, twelve events, five cities {#events}

Follow the rex from the first hackathon in London to the latest in Doha.

No event is listed right now. New ones appear on the Luma calendar first.

[Follow ClawBio on Luma](https://luma.com/clawbio){.md-button .md-button--primary}
[See all events](https://clawbio.ai/events/){.md-button}

## Who turns up {#crowd}

232 people registered to be in the room in Doha. Here they are, one small rex each, grouped by job title. You don't have to be a programmer.

Doha hackathon registrations on Luma, 4 Dec 2026, from [the opening talk](/presentations/doha-hackathon-2026/index.html). Another 95 registered online.

**At the first hackathon, people came from** Imperial College London, King's College London, The Crick Institute, UCL, QMUL, University of Westminster, Brunel University, PUCP Peru, FinalDose.ai, Canos.ai, Vivid-Dx, Flow.bio, FLock.io, Valink Tx and Inforcer.

* ![A large group standing in front of a wall of screens at the Boston hackathon](/assets/images/community/boston.webp) Boston, September 2026
* ![A group photo in front of a wood-panelled wall, with one person lying across the floor](/assets/images/community/london.webp) London, 2026
* ![People with laptops by tall windows at sunset](/assets/images/community/breakout.webp) Breakout hacking over White City
* ![A circle of people working on laptops](/assets/images/community/build.webp) Build time at Imperial
  {.cb-photos}

## Previous workshops you can still take {#workshops}

The slides and notebooks stay up. The Colab ones run in your browser, with nothing to install.

[See every talk and slide deck](/presentations/)

## What people built {#work}

A hackathon project can end up in the library, where any agent can call it. These did.

* **UK AI Agent Hackathon 2026** ClawBio won the biggest prize
* **AI London hackathon, March 2026** Genomebook took 3rd place
* **Cell Genomics, 2026** [Agentic genomics: from pipeline automation to autonomous validation](https://doi.org/10.1016/j.xgen.2026.101305)
  {.cb-wins}

## Meet the people {#people}

Crowns mark the three who run the project. The others here have a skill in the library with their name on it.

The herd at the top is GitHub's list of contributors ({{ source }}), with the AI accounts left out.

## Hatch your rex {#hatch}

Give it a name, pick a species and a colour, and it joins the herd in your browser.

\<HatchRex :labels="hatchery" @hatched="guest = $event">

[Commit on GitHub to join for real](https://github.com/ClawBio/ClawBio){.md-button .md-button--primary}

To be part of it for everyone, make your first commit on GitHub: the [contributing guide](/contributing/) shows how. Once your pull request is merged, a rex with your GitHub name joins the herd.

## Come and say hello {#slack .cb-call}

Contributors, skill authors and the people running the hackathons are in one workspace. Ask a question, share a skill or find a team. Here is a first message, if you want one.

```text-vue
Hi all, I'm {{ guest ? guest.name : '...' }}.
{{ guest ? `I just hatched a ${guest.dino.name} on the community page.` : 'I found you on the community page.' }}
I'd like to work on ...
```

[Join the Slack](https://clawbio.ai/join/slack/){.md-button .md-button--primary}

## How it is run {#project}

ClawBio is an open project. Start here to contribute, report a vulnerability or
follow releases.

* [Contributing](/contributing/): set up a checkout, add a skill, open a PR.
* [Governance](./governance) and [maintainers](./maintainers): how decisions are made.
* [Security policy](/reference/security): report vulnerabilities privately.
* [Changelog](./changelog) and [retired skills](/guide/concepts/skill-lifecycle#retired-skills).
* [Project brief](./brief): the one-page overview.

Join the conversation on [Slack](https://clawbio.ai/join/slack/)
or follow [events on Luma](https://luma.com/clawbio).
