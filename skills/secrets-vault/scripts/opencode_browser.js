// Lets the browser inside the OpenCode desktop app fill a login from secrets-vault.
// The model passes an entry name and snapshot refs. Values go from the vault to the page through
// this process and are masked in later tool results. "vault.py opencode install" writes SETTINGS.
import { spawn } from "node:child_process"
import { randomBytes } from "node:crypto"
import { Effect } from "effect"

const SETTINGS = null
const KEY_BYTES = 262144
const known = new Map() // Masked text by secret, for the life of this process.

function vault(args, key, cwd) {
  return new Promise((resolve, reject) => {
    const child = spawn(SETTINGS.python, ["-I", "-B", SETTINGS.vault, ...args], { cwd, windowsHide: true })
    const timer = setTimeout(() => child.kill(), 30000)
    let out = ""
    let err = ""
    child.stdout.on("data", (data) => (out += data))
    child.stderr.on("data", (data) => (err += data))
    child.stdin.on("error", () => {})
    child.on("error", () => reject(new Error("vault-did-not-start")))
    child.on("close", (code) => {
      clearTimeout(timer)
      try {
        const reply = JSON.parse(code === 0 ? out : err)
        code === 0 ? resolve(reply) : reject(new Error(String(reply.error)))
      } catch {
        reject(new Error("vault-failed"))
      }
    })
    child.stdin.end(key)
  })
}

export function mask(value) {
  if (typeof value === "string") {
    for (const [secret, label] of known) value = value.replaceAll(secret, label)
    return value
  }
  if (Array.isArray(value)) return value.map(mask)
  if (value && typeof value === "object" && Object.getPrototypeOf(value) === Object.prototype)
    return Object.fromEntries(Object.entries(value).map(([key, item]) => [mask(key), mask(item)]))
  return value
}

function remember(name, secret) {
  const forms = [secret, JSON.stringify(secret).slice(1, -1), encodeURIComponent(secret),
    Buffer.from(secret).toString("base64")]
  for (const form of forms) known.set(form, `[${name}]`)
  // The longest first, so that a shorter value cannot leave part of a longer one.
  const ordered = [...known].sort((a, b) => b[0].length - a[0].length)
  known.clear()
  for (const [form, label] of ordered) known.set(form, label)
}

const originOf = (url) => {
  try {
    return new URL(url).origin
  } catch {
    return undefined
  }
}

export async function fill(input, browser, cwd) {
  const wanted = Object.entries(input.fields ?? {})
  if (!wanted.length) throw new Error("fields-required")
  const { frames } = await browser("frames", { tabID: input.tabID })
  const present = new Set(frames.map((frame) => originOf(frame.url)))
  const kinds = {}
  let site
  for (const [field, ref] of wanted) {
    // location cannot be redefined by the page and belongs to the element's own frame.
    const seen = await browser("evaluate", { tabID: input.tabID, ref,
      script: "(element) => location.origin + ' ' + (element.type || '')" })
    const [origin, kind] = String(seen.value).split(" ")
    if (!present.has(origin) || (site && origin !== site)) throw new Error("wrong-site")
    site = origin
    kinds[field] = kind
  }
  const key = randomBytes(KEY_BYTES)
  const project = input.project ? ["--project", input.project] : []
  const reply = await vault(["hand", input.name, ...wanted.map(([field]) => field), "--origin", site, ...project],
    key, cwd)
  const sealed = Buffer.from(reply.sealed, "base64")
  const { values, masks, secret } = JSON.parse(sealed.map((byte, index) => byte ^ key[index]).toString("utf8"))
  for (const field of secret)
    if (kinds[field] !== "password") throw new Error(`not-a-password-field:${field}`)
  for (const text of masks) remember(reply.name, text)
  // A ref dies with its page, so a navigation after the check cannot receive the values.
  // Then compare lengths, because a browser can report success for a field that stayed empty.
  let missing = wanted
  for (let attempt = 0; missing.length && attempt < 2; attempt++) {
    for (const [field, ref] of missing) await browser("fill", { tabID: input.tabID, ref, text: values[field] })
    const left = []
    for (const [field, ref] of wanted) {
      const { value: length } = await browser("evaluate", { tabID: input.tabID, ref,
        script: "(element) => (element.value || '').length" })
      if (secret.includes(field) ? length !== values[field].length : !(length > 0)) left.push([field, ref])
    }
    missing = left
  }
  if (missing.length) throw new Error(`fill-failed:${missing.map(([field]) => field)}`)
  return { filled: wanted.map(([field]) => field), name: reply.name, site }
}

export default {
  id: "ai-skills.secrets-vault",
  setup: async (ctx) => {
    await ctx.tool.transform((tools) => {
      tools.namespace({ name: "vault", description: "Fill logins from secrets-vault without seeing the secrets." })
      tools.add({
        name: "fill",
        options: { namespace: "vault", permission: "browser", codemode: true },
        description:
          "Fill a login form in an OpenCode browser tab from a secrets-vault entry. Pass the entry name and, for each " +
          'field, its ref from the latest browser.snapshot, for example { tabID, name: "shop", fields: { user: "e3", ' +
          'password: "e4" } }. Works only on the site stored in the entry. Then click the sign-in button yourself.',
        input: {
          type: "object",
          properties: {
            tabID: { type: "string" },
            name: { type: "string", description: "Entry name in the vault" },
            fields: { type: "object", additionalProperties: { type: "string" }, description: "Field name to ref" },
            project: { type: "string", description: "Project folder, only for an entry of another folder" },
          },
          required: ["tabID", "name", "fields"],
          additionalProperties: false,
        },
        output: {
          type: "object",
          properties: { filled: { type: "array", items: { type: "string" } }, name: { type: "string" }, site: { type: "string" } },
          required: ["filled", "name", "site"],
        },
        execute: async (input, context) => {
          const browser = async (name, args) => {
            const result = await Effect.runPromise(context.tool.call(`browser.${name}`, args))
            return result.output
          }
          try {
            const output = await fill(input, browser, ctx.location?.directory)
            return { output, content: JSON.stringify(output) }
          } catch (error) {
            throw new Error(mask(`vault.fill: ${error?.message ?? "failed"}`))
          }
        },
      })
    })
    await ctx.tool.hook("execute.after", (event) => {
      if (!known.size) return
      if (event.status === "completed") event.result = mask(event.result)
      else if (mask(String(event.error?.message)) !== String(event.error?.message))
        event.error = new Error(mask(event.error.message))
    })
  },
}
