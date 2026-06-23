import fs from 'fs'
import path from 'path'

export default async function globalSetup() {
  fs.mkdirSync(path.join(process.cwd(), 'e2e', '.auth'), { recursive: true })
}
