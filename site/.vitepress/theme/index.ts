import { h } from 'vue'
import AIOnboarding from './AIOnboarding.vue'
import DefaultTheme from 'vitepress/theme'
import type { Theme } from 'vitepress'
import { installSearchFocusReturn } from './search-focus'
import './style.css'

export default {
  extends: DefaultTheme,
  Layout: () => h(DefaultTheme.Layout, null, { 'home-hero-before': () => h(AIOnboarding) }),
  enhanceApp() {
    // Client only: the hook also runs during static rendering.
    if (typeof window !== 'undefined') installSearchFocusReturn()
  }
} satisfies Theme
