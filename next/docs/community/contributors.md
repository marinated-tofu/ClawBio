---
url: https://clawbio.ai/docs/community/contributors.md
description: "Everyone who has committed to ClawBio on GitHub, with their contribution counts."
---

export const total = everyone.reduce((sum, { contributions }) => sum + contributions, 0)

# Contributors

ClawBio is built by **{github.contributors} people** with
**{total.toLocaleString('en-GB')} commits** between them.

## The commit race

The top ten contributors. Crowns mark the people who run the project.

## Everyone

Each card links to the contributor's GitHub profile; the count is commits on the default branch, as
GitHub counts them.

 ({
    title: login,
    details: `${contributions.toLocaleString('en-GB')} ${contributions === 1 ? 'commit' : 'commits'}`,
    link: html_url,
    icon: { src: `${avatar_url}?s=96`, alt: '', loading: 'lazy' },
  }))}
/>

List from the GitHub REST API (`/repos/ClawBio/ClawBio/contributors`),
read when the site is built ({source}). Bots are left out.
