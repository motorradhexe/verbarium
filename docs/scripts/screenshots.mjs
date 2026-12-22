// Screenshots for the documentation site, in German and English.
//
// Needs a running, *empty* instance (setup not yet done) — the script
// photographs the setup wizard first, then fills the instance with a small
// coffee glossary and photographs the main views.
//
//   docker compose down -v && docker compose up -d     # fresh development stack
//   cd frontend && npm install --no-save playwright && npx playwright install chromium
//   node ../docs/scripts/screenshots.mjs [http://localhost:5173]
//
// Output: docs/{de,en}/assets/screenshots/*.png, overwritten.

import { mkdirSync } from 'node:fs'
import { createRequire } from 'node:module'
import { fileURLToPath } from 'node:url'

// Resolve Playwright from the frontend, where the instructions install it.
const require = createRequire(new URL('../../frontend/package.json', import.meta.url))
const { chromium, request } = require('playwright')

const BASE = process.argv[2] ?? 'http://localhost:5173'
const PASSWORD = 'a coffee glossary for the docs'
const OUT = (lang) => fileURLToPath(new URL(`../${lang}/assets/screenshots/`, import.meta.url))
const LANGS = [
  { lang: 'de', locale: 'de-DE' },
  { lang: 'en', locale: 'en-GB' },
]

const people = {
  admin: { email: 'ada@example.org', display_name: 'Ada Admin' },
  contributor: { email: 'conny@example.org', display_name: 'Conny Contributor', role: 'contributor' },
  editor: { email: 'eddi@example.org', display_name: 'Eddi Editor', role: 'editor' },
  reviewer: { email: 'rita@example.org', display_name: 'Rita Reviewer', role: 'reviewer' },
}

// One browser per language: date fields and other native controls follow the
// browser's own language, not the page's.
const browsers = {}
for (const { lang, locale } of LANGS) {
  browsers[lang] = await chromium.launch({ args: [`--lang=${locale}`] })
}

async function page(lang, locale, who) {
  const context = await browsers[lang].newContext({
    locale,
    viewport: { width: 1200, height: 800 },
    deviceScaleFactor: 2,
  })
  const tab = await context.newPage()
  await tab.goto(BASE + '/')
  if (who) {
    await tab.locator('input[type=email]').fill(people[who].email)
    await tab.locator('input[type=password]').fill(PASSWORD)
    await tab.locator('button[type=submit]').click()
    await tab.locator('header button').last().waitFor()
  }
  tab.shoot = async (name, options = {}) => {
    await tab.waitForTimeout(400)
    await tab.screenshot({ path: OUT(lang) + name + '.png', ...options })
  }
  return tab
}

async function signedIn(who) {
  const api = await request.newContext({ baseURL: BASE })
  const response = await api.post('/api/auth/login', {
    data: { email: people[who].email, password: PASSWORD },
  })
  if (!response.ok()) throw new Error(`sign-in as ${who}: ${response.status()}`)
  return api
}

async function call(api, method, path, data) {
  const response = await api.fetch('/api' + path, { method, data })
  if (!response.ok()) {
    throw new Error(`${method} ${path}: ${response.status()} ${await response.text()}`)
  }
  return response.status() === 204 ? null : response.json()
}

function entry(language_code, designations, definition, extra = {}) {
  return {
    language_code,
    definition,
    designations: designations.map(([text, usage_status, more]) => ({ text, usage_status, ...more })),
    ...extra,
  }
}

// --- 1. The setup wizard, before anything exists --------------------------

for (const { lang, locale } of LANGS) {
  mkdirSync(OUT(lang), { recursive: true })
  const tab = await page(lang, locale)
  await tab.locator('form').waitFor()
  await tab.shoot('setup', { fullPage: true })
  await tab.context().close()
}

// --- 2. A small coffee glossary --------------------------------------------

const anonymous = await request.newContext({ baseURL: BASE })
await call(anonymous, 'POST', '/setup', {
  workspace_name: 'Kaffee',
  languages: [{ code: 'de' }, { code: 'en' }],
  admin_email: people.admin.email,
  admin_display_name: people.admin.display_name,
  admin_password: PASSWORD,
})

const admin = await signedIn('admin')
for (const who of ['contributor', 'editor', 'reviewer']) {
  await call(admin, 'POST', '/users', { ...people[who], password: PASSWORD })
}
const espressoDomain = await call(admin, 'POST', '/domains', { name: 'Zubereitung' })
const beanDomain = await call(admin, 'POST', '/domains', { name: 'Bohne und Röstung' })

async function approve(api, concept) {
  for (const term of concept.term_entries) {
    let version = term.version
    for (const action of ['submit', 'start_review', 'approve']) {
      ;({ version } = await call(api, 'POST', `/terms/${term.id}/transition`, { version, action }))
    }
  }
}

const grind = await call(admin, 'POST', '/concepts', {
  domain_ids: [espressoDomain.id],
  terms: [
    entry(
      'de',
      [
        ['Mahlgrad', 'preferred', { part_of_speech: 'noun', gender: 'masculine' }],
        ['Mahlfeinheit', 'admitted', { part_of_speech: 'noun', gender: 'feminine' }],
        ['Malgrad', 'forbidden', { usage_note: 'Rechtschreibfehler, kommt in alten Handbüchern vor' }],
      ],
      'Feinheit, mit der Kaffeebohnen gemahlen werden; bestimmt die Extraktionszeit.',
      { context_example: 'Für Espresso den Mahlgrad feiner einstellen.' },
    ),
    entry(
      'en',
      [
        ['grind size', 'preferred'],
        ['grind setting', 'admitted'],
      ],
      'How finely coffee beans are ground; governs extraction time.',
    ),
  ],
})
await approve(admin, grind)

const espresso = await call(admin, 'POST', '/concepts', {
  domain_ids: [espressoDomain.id],
  terms: [
    entry('de', [['Espresso', 'preferred'], ['Expresso', 'forbidden']], 'Kaffeegetränk, bei dem heißes Wasser unter Druck durch fein gemahlenen Kaffee gepresst wird.'),
    entry('en', [['espresso', 'preferred'], ['expresso', 'forbidden']], 'Coffee brewed by forcing hot water under pressure through finely ground coffee.'),
  ],
})
await approve(admin, espresso)

const roast = await call(admin, 'POST', '/concepts', {
  domain_ids: [beanDomain.id],
  terms: [entry('de', [['Röstgrad', 'preferred']], 'Wie stark Kaffeebohnen geröstet sind, von hell bis dunkel.')],
})
await approve(admin, roast)

const machine = await call(admin, 'POST', '/concepts', {
  domain_ids: [espressoDomain.id],
  terms: [
    entry('de', [['Kaffeevollautomat', 'preferred']], 'Gerät, das Kaffee auf Knopfdruck mahlt, brüht und ausgibt.'),
    entry('en', [['bean-to-cup machine', 'preferred']], 'Machine that grinds, brews, and dispenses coffee at the press of a button.'),
  ],
})
await approve(admin, machine)
const oldMachine = await call(admin, 'POST', '/concepts', {
  terms: [entry('de', [['Kaffeeautomat', 'preferred']], 'Älterer Sammelbegriff für Geräte zur Kaffeezubereitung.')],
})
await call(admin, 'POST', `/concepts/${oldMachine.id}/deprecate`, { superseded_by_id: machine.id })

// The contributor's own proposals: one submitted, one still a draft.
const contributor = await signedIn('contributor')
const portafilter = await call(contributor, 'POST', '/concepts', {
  domain_ids: [espressoDomain.id],
  terms: [
    entry(
      'de',
      [['Siebträger', 'preferred'], ['Portafilter', 'admitted', { usage_note: 'Im Handel üblich, in der Doku vermeiden' }]],
      'Griff mit Sieb, in dem das Kaffeemehl beim Brühen eines Espressos liegt.',
    ),
    entry('en', [['portafilter', 'preferred']], 'Handle holding the basket of ground coffee while brewing espresso.'),
  ],
})
for (const term of portafilter.term_entries) {
  await call(contributor, 'POST', `/terms/${term.id}/transition`, {
    version: term.version,
    action: 'submit',
  })
}
await call(contributor, 'POST', '/concepts', {
  domain_ids: [espressoDomain.id],
  terms: [entry('de', [['Crema', 'preferred']], 'Haselnussbraune Schaumschicht auf einem Espresso.')],
})

// --- 3. The views, once per language ---------------------------------------

for (const { lang, locale } of LANGS) {
  const t = (de, en) => (lang === 'de' ? de : en)

  const editor = await page(lang, locale, 'editor')
  await editor.shoot('term-list')
  await editor.goto(`${BASE}/?missing_language=en`)
  await editor.locator('tbody tr').first().waitFor()
  await editor.shoot('gap-filter')

  await editor.goto(`${BASE}/concepts/${grind.id}`)
  await editor.locator('article').first().waitFor()
  await editor.shoot('concept', { fullPage: true })

  await editor.locator('article').first().getByRole('button', { name: t('Bearbeiten', 'Edit') }).click()
  const details = editor.locator('.designation__details').nth(2)
  await details.locator('summary').click()
  await details.scrollIntoViewIfNeeded()
  await editor.locator('fieldset').first().screenshot({ path: OUT(lang) + 'designations.png' })

  await editor.goto(`${BASE}/concepts/new`)
  await editor.locator('select.select--language option[value=de]').waitFor({ state: 'attached' })
  await editor.locator('select.select--language').selectOption('de')
  await editor.locator('fieldset input').first().fill('Mahlfeinheit')
  await editor.locator('aside.hint').waitFor()
  await editor.shoot('duplicate-hint')

  await editor.goto(`${BASE}/concepts/${oldMachine.id}`)
  await editor.locator('article').first().waitFor()
  await editor.shoot('retired')

  // The retire dialog with a successor chosen — cancelled, nothing changes.
  await editor.goto(`${BASE}/concepts/${roast.id}`)
  await editor.locator('article').first().waitFor()
  await editor.getByRole('button', { name: t('Außer Dienst stellen', 'Retire') }).click()
  const dialog = editor.locator('form.panel').first()
  await dialog.locator('input[type=search]').pressSequentially('Kaffeevoll')
  await dialog.getByRole('button', { name: t('Auswählen', 'Choose') }).first().click()
  await dialog.screenshot({ path: OUT(lang) + 'retire-successor.png' })
  await dialog.getByRole('button', { name: t('Abbrechen', 'Cancel') }).click()
  await editor.goto(`${BASE}/check`)
  await editor.locator('select.select--language option[value=de]').waitFor({ state: 'attached' })
  await editor.locator('select.select--language').selectOption(lang)
  await editor
    .locator('textarea')
    .fill(
      t(
        'Stellen Sie den Malgrad feiner, wenn der Expresso zu schnell durchläuft.',
        'Choose a finer grind size if the expresso runs through too fast.',
      ),
    )
  await editor.locator('main button[type=submit]').click()
  await editor.locator('mark').first().waitFor()
  await editor.shoot('check')

  // An import up to the preview; nothing is saved.
  await editor.goto(`${BASE}/import`)
  await editor.locator('input[type=file]').setInputFiles({
    name: t('glossar.csv', 'glossary.csv'),
    mimeType: 'text/csv',
    buffer: Buffer.from(
      t(
        'Deutsch;Definition DE;Verboten DE;Englisch;Domäne\n' +
          'Tamper;Stempel zum Andrücken des Kaffeemehls.;Temper;tamper;Zubereitung\n' +
          'Bezug;Vorgang, bei dem der Kaffee in die Tasse läuft.;;shot;Zubereitung\n' +
          'Mahlgrad;;;;\n',
        'English,Definition EN,Forbidden EN,German,Domain\n' +
          'tamper,Tool for pressing down ground coffee.,temper,Tamper,Zubereitung\n' +
          'shot,A single extraction of espresso.,,Bezug,Zubereitung\n' +
          'grind size,,,,\n',
      ),
    ),
  })
  await editor.locator('.outcome').waitFor()
  await editor.shoot('import', { fullPage: true })
  await editor.context().close()

  // Administration: accounts and workspace, then a language that is in use.
  const ada = await page(lang, locale, 'admin')
  await ada.goto(`${BASE}/admin`)
  await ada.locator('tbody tr').first().waitFor()
  await ada.locator('.language-list li').first().waitFor()
  await ada.shoot('admin')
  const workspace = ada.locator('section.panel').nth(1)
  await workspace.getByRole('button', { name: t('Entfernen: de', 'Remove: de') }).click()
  await workspace.getByRole('button', { name: t('Sprachen speichern', 'Save languages') }).click()
  await workspace.locator('[role=alert]').waitFor()
  await workspace.screenshot({ path: OUT(lang) + 'languages-in-use.png' })
  await ada.context().close()

  const reviewer = await page(lang, locale, 'reviewer')
  await reviewer.goto(`${BASE}/queue`)
  await reviewer.locator('tbody tr').first().waitFor()
  await reviewer.shoot('review-queue')
  await reviewer.goto(`${BASE}/concepts/${portafilter.id}`)
  await reviewer.locator('article').first().waitFor()
  await reviewer.shoot('review-entry', { fullPage: true })
  await reviewer.context().close()

  const author = await page(lang, locale, 'contributor')
  await author.getByRole('link', { name: t('Meine Vorschläge', 'My proposals') }).click()
  await author.locator('tbody tr').first().waitFor()
  await author.shoot('my-proposals')
  await author.context().close()
}

for (const browser of Object.values(browsers)) await browser.close()
console.log('Screenshots written to docs/de/assets/screenshots and docs/en/assets/screenshots')
