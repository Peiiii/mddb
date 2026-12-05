<script setup>
import { ref } from 'vue'
import { aiOnboardingPrompt } from './ai-onboarding.mjs'
const status = ref('')
const field = ref(null)
async function copyPrompt() {
  try {
    await navigator.clipboard.writeText(aiOnboardingPrompt)
    status.value = '已复制。发给你的 AI，再说说你想做什么。'
  } catch {
    field.value?.focus()
    field.value?.select()
    status.value = '浏览器未允许自动复制，提示词已选中，请按 ⌘C / Ctrl+C。'
  }
}
</script>
<template>
  <section class="ai-onboarding" aria-labelledby="ai-onboarding-title">
    <div class="ai-onboarding-heading">
      <div><p class="ai-kicker">让你的 AI 接手</p><h2 id="ai-onboarding-title">复制这段话，交给你的 AI。</h2></div>
      <button class="ai-copy" @click="copyPrompt">复制给我的 AI</button>
    </div>
    <p class="ai-description">把下面这段话发给你的 AI。它会自己读取文档、安装 MDDB、接入 Skill，再按你的要求管理 Markdown。</p>
    <textarea ref="field" aria-label="给 AI 的接入提示词预览" :value="aiOnboardingPrompt" readonly rows="4" spellcheck="false"></textarea>
    <p class="ai-copy-status" role="status">{{ status }}</p>
    <a class="ai-demo" href="/demos/workspace/" target="_self">先在线体验：可编辑的列表、待办和表格 →</a>
  </section>
</template>
<style scoped>
.ai-onboarding{max-width:1152px;margin:24px auto 48px;padding:28px;border:1px solid var(--vp-c-divider);border-radius:16px;background:var(--vp-c-bg-soft)}
.ai-onboarding-heading{display:flex;align-items:center;justify-content:space-between;gap:20px;flex-wrap:wrap}
.ai-kicker{font-size:12px;font-weight:650;color:var(--vp-c-brand-1);margin-bottom:6px}
h2{font-size:24px;line-height:1.4;letter-spacing:-.02em;font-weight:650}
.ai-copy{background:var(--vp-button-brand-bg);color:var(--vp-button-brand-text);font-size:14px;font-weight:650;min-height:44px;padding:10px 22px;border-radius:8px;cursor:pointer}
.ai-copy:hover{background:var(--vp-button-brand-hover-bg);color:var(--vp-button-brand-hover-text)}
.ai-copy:focus-visible,.ai-demo:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:3px}
.ai-description{margin:14px 0;color:var(--vp-c-text-2);font-size:14px;line-height:1.7}
textarea{display:block;resize:vertical;width:100%;box-sizing:border-box;background:var(--vp-c-bg);color:var(--vp-c-text-1);border:1px solid var(--vp-c-divider);border-radius:8px;padding:14px;font:13px/1.7 var(--vp-font-family-base)}
textarea:focus-visible{outline:2px solid var(--vp-c-brand-1);outline-offset:2px}
.ai-copy-status{font-size:13px;line-height:1.6;color:var(--vp-c-brand-1);margin-top:8px;min-height:21px}
.ai-demo{display:inline-flex;align-items:center;min-height:40px;color:var(--vp-c-brand-1);font-size:14px;font-weight:600}
@media(max-width:1200px){.ai-onboarding{margin-left:32px;margin-right:32px}}
@media(max-width:640px){.ai-onboarding{margin:12px 24px 32px;padding:20px}.ai-copy{width:100%}h2{font-size:21px}}
</style>
