import DefaultTheme from 'vitepress/theme'
import type { Theme } from 'vitepress'
import { installSearchFocusReturn } from './search-focus'
import './style.css'

export default {
  extends: DefaultTheme,
  enhanceApp() {
    // Client only: the hook also runs during static rendering.
    if (typeof window !== 'undefined') installSearchFocusReturn()
  }
} satisfies Theme
