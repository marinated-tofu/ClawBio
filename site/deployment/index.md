---
title: Deployment
description: Deploy ClawBio to Docker, Railway, or your own private cloud.
options:
  - icon: 🐳
    title: Docker
    details: Containerise ClawBio with Docker and docker-compose. Volume mounts for genomic data, GPU passthrough for ML skills.
    link: /docs/deployment/docker
  - icon: 🚂
    title: Railway
    details: One-click cloud deployment with persistent storage, environment variables, and custom domains.
    link: /docs/deployment/railway
  - icon: 🔒
    title: Private cloud
    details: Self-hosted on AWS, GCP, or Azure. Kubernetes, VPN, and air-gapped options for sensitive genomic data.
    link: /docs/deployment/private-cloud
---

<script setup lang="ts">
import { VPFeatures } from 'vitepress/theme'
</script>

# Deployment

Run ClawBio beyond your laptop. Choose the deployment option that fits your needs.

<VPFeatures :features="$frontmatter.options" />

## Which option?

| Requirement               | Docker | Railway | Private cloud |
| ------------------------- | ------ | ------- | ------------- |
| Local development         | ✅     | —       | —             |
| Quick cloud deploy        | —      | ✅      | —             |
| GPU for ML skills         | ✅     | —       | ✅            |
| Data residency compliance | —      | —       | ✅            |
| Air-gapped / no internet  | —      | —       | ✅            |
| Cost                      | Free   | ~$5/mo  | Variable      |
