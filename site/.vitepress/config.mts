import { execFileSync } from 'node:child_process'
import { resolve } from 'node:path'
import { defineConfig } from 'vitepress'
import { searchOptions, tokenize } from './search-tokenize.mjs'
import { SITE_URL, writeAiFiles } from './ai-files.mjs'

const repo = 'https://github.com/Peiiii/mddb'
const npm = 'https://www.npmjs.com/package/@peiiii/mddb'
const siteUrl = SITE_URL

export default defineConfig({
  lang: 'zh-CN',
  title: 'MDDB',
  titleTemplate: ':title · MDDB 文档',
  description: '一份人可以直接编辑、Agent 可以结构化读写的 Markdown 数据库。',
  srcDir: 'src',
  cleanUrls: true,
  // These standalone HTML pages are generated at buildEnd; check-site resolves them.
  ignoreDeadLinks: [/^\/demos\/(?:workspace|project-board|expense-report|retrieval-lab)\/(?:index)?$/],
  lastUpdated: false,
  sitemap: { hostname: siteUrl },
  // Raw Skill, contracts and llms.txt for AI agents, copied from canonical
  // repository files into the build output (see ai-files.mjs).
  buildEnd: ({ outDir }) => {
    writeAiFiles(outDir)
    execFileSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'), [resolve('scripts/build-demos.py'), outDir], { stdio: 'inherit' })
    execFileSync(process.env.PYTHON || (process.platform === 'win32' ? 'python' : 'python3'), [resolve('scripts/build-workspace.py'), outDir], { stdio: 'inherit' })
  },
  head: [
    ['link', { rel: 'icon', type: 'image/svg+xml', href: '/logo.svg' }],
    ['link', { rel: 'alternate', type: 'text/plain', href: '/llms.txt', title: 'llms.txt' }],
    ['meta', { name: 'theme-color', content: '#16634d' }],
    ['meta', { property: 'og:type', content: 'website' }],
    ['meta', { property: 'og:title', content: 'MDDB 文档' }],
    ['meta', { property: 'og:description', content: '用 SQL 查询、结构化编辑并交给 Agent 的 Markdown 数据库。' }]
  ],
  markdown: {
    theme: { light: 'github-light', dark: 'github-dark' },
    codeCopyButtonTitle: '复制代码'
  },
  themeConfig: {
    logo: { src: '/logo.svg', alt: 'MDDB' },
    siteTitle: 'MDDB',
    nav: [
      { text: '指南', link: '/guide/introduction', activeMatch: '^/guide/' },
      { text: '参考', link: '/reference/cli', activeMatch: '^/(reference|skill)/' },
      { text: '在线体验', link: '/examples/', activeMatch: '^/(examples|demos)/' },
      {
        text: 'v0.1.0',
        items: [
          { text: 'npm：@peiiii/mddb', link: npm },
          { text: 'llms.txt（AI 索引）', link: `${siteUrl}/llms.txt` },
          { text: 'GitHub Releases', link: `${repo}/releases` },
          { text: '贡献指南', link: `${repo}/blob/main/CONTRIBUTING.md` },
          { text: 'English README', link: `${repo}#readme` }
        ]
      }
    ],
    sidebar: {
      '/guide/': guideSidebar(),
      '/reference/': referenceSidebar(),
      '/skill/': referenceSidebar(),
      '/examples/': examplesSidebar()
    },
    socialLinks: [
      { icon: 'github', link: repo, ariaLabel: 'GitHub 仓库' },
      { icon: 'npm', link: npm, ariaLabel: 'npm 包' }
    ],
    editLink: {
      pattern: `${repo}/edit/main/site/src/:path`,
      text: '在 GitHub 上编辑此页'
    },
    footer: {
      message: 'MIT 许可证发布 · 示例数据均为合成数据 · 工作空间与资源 API 只在你自己的电脑上运行',
      copyright: 'MDDB 项目'
    },
    search: {
      provider: 'local',
      options: {
        miniSearch: {
          options: { tokenize },
          searchOptions
        },
        translations: {
          button: { buttonText: '搜索文档', buttonAriaLabel: '搜索文档' },
          modal: {
            displayDetails: '显示详细列表',
            resetButtonTitle: '清除查询',
            backButtonTitle: '关闭搜索',
            noResultsText: '没有找到相关结果',
            footer: {
              selectText: '选择',
              selectKeyAriaLabel: '回车',
              navigateText: '切换',
              navigateUpKeyAriaLabel: '上箭头',
              navigateDownKeyAriaLabel: '下箭头',
              closeText: '关闭',
              closeKeyAriaLabel: 'Esc'
            }
          }
        }
      }
    },
    outline: { level: [2, 3], label: '本页目录' },
    docFooter: { prev: '上一页', next: '下一页' },
    darkModeSwitchLabel: '外观',
    lightModeSwitchTitle: '切换到浅色模式',
    darkModeSwitchTitle: '切换到深色模式',
    sidebarMenuLabel: '目录',
    returnToTopLabel: '回到顶部',
    langMenuLabel: '语言',
    externalLinkIcon: true,
    notFound: {
      title: '页面不存在',
      quote: '这个地址没有对应的文档。它可能已被移动，或者链接输入有误。',
      linkLabel: '返回首页',
      linkText: '返回首页'
    }
  }
})

function guideSidebar() {
  return [
    {
      text: '开始',
      items: [
        { text: '介绍', link: '/guide/introduction' },
        { text: '安装', link: '/guide/installation' },
        { text: '快速开始', link: '/guide/quickstart' }
      ]
    },
    {
      text: '人工使用',
      items: [
        { text: '本机工作空间', link: '/guide/workspace' },
        { text: '列表、待办与表格', link: '/guide/lists-and-tables' },
        { text: 'Markdown 数据格式', link: '/guide/markdown-format' },
        { text: '报告与只读视图', link: '/guide/reports' }
      ]
    },
    {
      text: 'Agent 协作',
      items: [
        { text: 'Agent 与 Skill', link: '/guide/agent' },
        { text: 'AI 访问与 Skill 安装', link: '/guide/ai-access' },
        { text: '预览、保存与版本冲突', link: '/guide/safe-writes' }
      ]
    },
    {
      text: '其他',
      items: [
        { text: '边界与常见问题', link: '/guide/faq' }
      ]
    }
  ]
}

function referenceSidebar() {
  return [
    {
      text: '参考',
      items: [
        { text: 'CLI 命令', link: '/reference/cli' },
        { text: '本机资源 API', link: '/reference/resource-api' }
      ]
    },
    {
      text: 'Agent Skill',
      items: [
        { text: 'Skill 原文', link: '/skill/' },
        { text: 'Skill 资源参考', link: '/skill/references/resources' }
      ]
    }
  ]
}

function examplesSidebar() {
  return [
    {
      text: '合成数据示例',
      items: [
        { text: '概览与运行方式', link: '/examples/' },
        { text: '项目进度板', link: '/examples/project-board' },
        { text: '费用报告', link: '/examples/expense-report' },
        { text: '检索回归实验室', link: '/examples/retrieval-lab' }
      ]
    }
  ]
}
