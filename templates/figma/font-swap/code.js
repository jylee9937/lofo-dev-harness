// Font swap (lofo-dev-harness): switch a Figma file between the font the design uses and a
// font that Figma automation (use_figma, the Figma MCP server) can load.
//
// Why: automation runs in Figma's own environment and may fail to load a font that is installed
// only on your computer. Claude draws with AUTOMATION_FONT; this plugin runs in the Figma desktop
// app, which sees your local fonts, and switches the text back to DESIGN_FONT.
//
// Setup: set the values below, then in the Figma desktop app:
// Plugins → Development → Import plugin from manifest… → choose manifest.json.
// Use: "Switch to the automation font" before Claude edits the file, "Switch to the design font" after.

const DESIGN_FONT = 'Pretendard'
const AUTOMATION_FONT = 'Noto Sans KR'

// Style to use when switching to the design font, by automation style name. A style that is not
// listed keeps its name. Example: the app ships only Regular and Bold, so Medium becomes Bold.
const TO_DESIGN = {
  // Medium: 'Bold',
}

// Page names to touch. Empty means every page. List your own pages to leave a library's pages alone.
const PAGES = []

// Text styles remember their automation style here, so switching back is exact.
const ORIGINAL = 'fontSwapAutomationStyle'

const loaded = new Set()

async function load(font) {
  const key = font.family + '|' + font.style
  if (loaded.has(key)) return
  await figma.loadFontAsync(font)
  loaded.add(key)
}

function designStyle(style) {
  return TO_DESIGN[style] || style
}

function automationStyle(style) {
  // Reverse TO_DESIGN only when it is unambiguous.
  const keys = Object.keys(TO_DESIGN).filter((k) => TO_DESIGN[k] === style)
  return keys.length === 1 ? keys[0] : style
}

async function swapStyles(toDesign, from, to) {
  const done = []
  const skipped = []
  for (const st of await figma.getLocalTextStylesAsync()) {
    if (st.fontName.family !== from) continue
    const saved = st.getPluginData(ORIGINAL)
    const style = toDesign ? designStyle(st.fontName.style) : (saved || automationStyle(st.fontName.style))
    try {
      await load(st.fontName)
      await load({ family: to, style })
    } catch (e) {
      skipped.push(st.name + ' → ' + to + ' ' + style)
      continue
    }
    if (toDesign) st.setPluginData(ORIGINAL, st.fontName.style)
    st.fontName = { family: to, style }
    done.push(st.name)
  }
  return { done, skipped }
}

// Text that is not bound to a text style, such as text an automated edit set directly.
async function swapLooseText(toDesign, from, to) {
  let count = 0
  const skipped = new Set()
  for (const page of figma.root.children) {
    if (PAGES.length && !PAGES.includes(page.name)) continue
    await page.loadAsync()
    for (const node of page.findAllWithCriteria({ types: ['TEXT'] })) {
      if (node.hasMissingFont) {
        skipped.add(node.name)
        continue
      }
      for (const seg of node.getStyledTextSegments(['fontName', 'textStyleId'])) {
        if (seg.textStyleId || seg.fontName.family !== from) continue
        const style = toDesign ? designStyle(seg.fontName.style) : automationStyle(seg.fontName.style)
        try {
          await load(seg.fontName)
          await load({ family: to, style })
        } catch (e) {
          skipped.add(to + ' ' + style)
          continue
        }
        node.setRangeFontName(seg.start, seg.end, { family: to, style })
        count++
      }
    }
  }
  return { count, skipped: [...skipped] }
}

async function run(toDesign) {
  const from = toDesign ? AUTOMATION_FONT : DESIGN_FONT
  const to = toDesign ? DESIGN_FONT : AUTOMATION_FONT
  const styles = await swapStyles(toDesign, from, to)
  const loose = await swapLooseText(toDesign, from, to)
  const skipped = styles.skipped.concat(loose.skipped)
  return 'Switched ' + styles.done.length + ' text styles and ' + loose.count + ' other text runs to ' + to
    + (skipped.length ? '. Skipped: ' + skipped.slice(0, 5).join(', ') + (skipped.length > 5 ? ', …' : '') : '')
}

run(figma.command !== 'to-automation').then(
  (message) => figma.closePlugin(message),
  (e) => figma.closePlugin('Failed: ' + ((e && e.message) || e) + '. Is ' + DESIGN_FONT + ' installed on this computer?')
)
