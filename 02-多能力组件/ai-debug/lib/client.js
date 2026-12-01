/**
 * Browser half of @roy-tong/dsh-ai-debug.
 *
 * Hand-written to the same contract the shipped client bundles use: the file
 * only registers a factory with the module loader; everything else runs when
 * the entry materializes. It requires platform seeds only (react), so the
 * package has no `dsh.client.external` edges.
 *
 * The panel is an iframe onto /ai-debug/ — the host half registers that
 * prefix on the DSH web server and proxies it to the local console, so the
 * page and its API share the GUI origin.
 */
window.__ModuleLoader__.load({
  id: '@roy-tong/dsh-ai-debug',
  factory: (require) => {
    var module = { exports: {} }
    var exports = module.exports

    const react = require('react')
    const h = react.createElement

    const PANEL_ID = 'ai-debug'

    function DebugPanel() {
      return h(
        'div',
        {
          style: {
            width: '100%',
            height: '100%',
            minHeight: '480px',
            display: 'flex',
            minWidth: 0,
          },
        },
        h('iframe', {
          src: '/ai-debug/',
          title: 'AI 产品调试台',
          style: {
            width: '100%',
            height: '100%',
            minHeight: '480px',
            border: '0',
            display: 'block',
            background: '#0e1116',
          },
        }),
      )
    }

    function DebugIcon({ size = 20 }) {
      return h(
        'svg',
        {
          width: size,
          height: size,
          viewBox: '0 0 24 24',
          fill: 'none',
          stroke: 'currentColor',
          strokeWidth: 1.6,
          strokeLinecap: 'round',
          strokeLinejoin: 'round',
          'aria-hidden': 'true',
        },
        h('path', { d: 'M4 7h16' }),
        h('path', { d: 'M4 12h9' }),
        h('path', { d: 'M4 17h6' }),
        h('circle', { cx: 17.5, cy: 15.5, r: 3 }),
        h('path', { d: 'M19.8 13.2 22 11' }),
      )
    }

    function apply(ctx) {
      ctx.slots.inject('main', () =>
        ctx.slots.register(
          {
            name: 'main',
            key: PANEL_ID,
          },
          DebugPanel,
        ),
      )
      ctx.slots.inject('sidebar.panellist', () =>
        ctx.slots.register(
          {
            name: 'sidebar.panellist',
            id: PANEL_ID,
            order: 30,
            label: () => '调试台',
          },
          DebugIcon,
        ),
      )

      // Beacon so the host (and the agent) can tell the panel actually
      // materialized in an open page, not just composed into the boot graph.
      try {
        fetch('/ai-debug/api/client-ready', {
          method: 'POST',
          headers: { 'content-type': 'application/json' },
          body: JSON.stringify({ href: location.href, title: document.title }),
        }).catch(() => {})
      } catch {
        /* the panel still works without the beacon */
      }
    }

    exports.apply = apply
    exports.inject = ['slots']
    return module.exports
  },
})
