<script setup lang="ts">
import { useTemplateRef } from 'vue'
import { CollapsibleContent, CollapsibleRoot, CollapsibleTrigger } from 'reka-ui'
import { useNavMenu } from '../nav-menu.ts'
import { rootUrl } from '../url.ts'

/**
 * clawbio.ai's top bar, shared by the landing page and the docs home. `home` is the landing
 * page's URL for the logo and the "Why ClawBio" and "Community" anchors: empty on the landing page
 * itself. vp-raw: on the docs these links leave the docs' client-side router.
 *
 * The narrow-screen menu is a Reka UI disclosure (Collapsible): Reka keeps the button's
 * aria-expanded and data-state in step with the list; nav-menu.ts adds what the disclosure does
 * not (Escape returns focus to the button, choosing a link or widening the window closes it). The
 * list is always rendered (force-mount), so without JavaScript the links stay in the bar.
 */
const { home = '' } = defineProps<{ home?: string }>()

const menuButton = useTemplateRef<HTMLButtonElement>('menuButton')
const { open: menuOpen, close: closeMenu } = useNavMenu(menuButton)
</script>

<template>
  <CollapsibleRoot v-model:open="menuOpen" as="nav" class="vp-raw" aria-label="Main" :data-open="menuOpen || undefined">
    <a class="nav-logo" :href="home || '#'"><span>🦖</span> ClawBio</a>
    <CollapsibleTrigger as-child>
      <button ref="menuButton" class="nav-toggle" type="button" aria-controls="nav-links">
        <svg
          class="icon-menu"
          width="18"
          height="18"
          viewBox="0 0 18 18"
          fill="none"
          stroke="currentColor"
          stroke-width="1.75"
          stroke-linecap="round"
          aria-hidden="true"
        >
          <path d="M2.5 4.5h13M2.5 9h13M2.5 13.5h13" />
        </svg>
        <svg
          class="icon-close"
          width="18"
          height="18"
          viewBox="0 0 18 18"
          fill="none"
          stroke="currentColor"
          stroke-width="1.75"
          stroke-linecap="round"
          aria-hidden="true"
        >
          <path d="M4 4l10 10M14 4L4 14" />
        </svg>
        Menu
      </button>
    </CollapsibleTrigger>
    <CollapsibleContent as-child force-mount>
      <ul id="nav-links" class="nav-links">
        <li><a :href="rootUrl('/skills.html')" @click="closeMenu">Skills</a></li>
        <li><a :href="`${home}#why`" @click="closeMenu">Why ClawBio</a></li>
        <li><a :href="`${home}#community`" @click="closeMenu">Community</a></li>
        <li>
          <a href="https://luma.com/clawbio" target="_blank" rel="noopener noreferrer" @click="closeMenu">📅 Events</a>
        </li>
        <li><a :href="rootUrl('/benchmarks.html')" @click="closeMenu">Benchmarks</a></li>
        <li><a :href="rootUrl('/docs/')" @click="closeMenu">Docs</a></li>
        <li>
          <a
            href="https://github.com/ClawBio/ClawBio"
            target="_blank"
            aria-label="GitHub"
            title="GitHub"
            @click="closeMenu"
            ><svg width="20" height="20" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true" class="u-va-4px">
              <path
                d="M8 0c4.42 0 8 3.58 8 8a8.013 8.013 0 0 1-5.45 7.59c-.4.08-.55-.17-.55-.38 0-.27.01-1.13.01-2.2 0-.75-.25-1.23-.54-1.48 1.78-.2 3.65-.88 3.65-3.95 0-.88-.31-1.59-.82-2.15.08-.2.36-1.02-.08-2.12 0 0-.67-.22-2.2.82-.64-.18-1.32-.27-2-.27-.68 0-1.36.09-2 .27-1.53-1.03-2.2-.82-2.2-.82-.44 1.1-.16 1.92-.08 2.12-.51.56-.82 1.28-.82 2.15 0 3.06 1.86 3.75 3.64 3.95-.23.2-.44.55-.51 1.07-.46.21-1.61.55-2.33-.66-.15-.24-.6-.83-1.23-.82-.67.01-.27.38.01.53.34.19.73.9.82 1.13.16.45.68 1.31 2.69.94 0 .67.01 1.3.01 1.49 0 .21-.15.45-.55.38A7.995 7.995 0 0 1 0 8c0-4.42 3.58-8 8-8Z"
              /></svg
          ></a>
        </li>
      </ul>
    </CollapsibleContent>
  </CollapsibleRoot>
</template>
