---
url: https://clawbio.ai/ClawBio/before-rewrite/docs/deployment.md
description: "Deploy ClawBio to Docker, Railway, or your own private cloud."
---
# Deployment

Run ClawBio beyond your laptop. Choose the deployment option that fits your needs.

## Which Option?

| Requirement               | Docker | Railway | Private Cloud |
| ------------------------- | ------ | ------- | ------------- |
| Local development         | ✅     | —       | —             |
| Quick cloud deploy        | —      | ✅      | —             |
| GPU for ML skills         | ✅     | —       | ✅            |
| Data residency compliance | —      | —       | ✅            |
| Air-gapped / no internet  | —      | —       | ✅            |
| Cost                      | Free   | ~$5/mo  | Variable      |

<!--@include: @/.vitepress/parts/deployment/docker.md-->

<!--@include: @/.vitepress/parts/deployment/railway.md-->

<!--@include: @/.vitepress/parts/deployment/private-cloud.md-->
