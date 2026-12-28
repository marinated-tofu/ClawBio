// oxlint-disable-next-line unicorn/require-module-specifiers -- makes this file a module, so that it adds to 'vue'
export {}

declare module 'vue' {
  interface SVGAttributes {
    hidden?: boolean
  }
}
