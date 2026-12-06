// Bun runs this entry point from the packaged backend directory.
import { spawn } from 'node:child_process'
import { mkdirSync } from 'node:fs'
import { homedir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'

const runtime = fileURLToPath(new URL('./runtime/', import.meta.url))
const data = process.env.ND_DATAFOLDER || join(process.env.XDG_DATA_HOME || join(homedir(), '.local/share'), 'navidrome')
const music = process.env.ND_MUSICFOLDER || join(homedir(), 'Music')
mkdirSync(data, { recursive: true, mode: 0o700 })
mkdirSync(music, { recursive: true })
const child = spawn(join(runtime, 'navidrome'), [], {
  stdio: 'inherit',
  env: {
    ...process.env,
    ND_ADDRESS: '127.0.0.1',
    ND_PORT: process.env.PORT || '4533',
    ND_DATAFOLDER: data,
    ND_MUSICFOLDER: music,
    ND_FFMPEGPATH: join(runtime, 'ffmpeg')
  }
})
for (const signal of ['SIGTERM', 'SIGINT'] as const) {
  process.on(signal, () => child.kill(signal))
}
child.on('error', error => { console.error(error.message); process.exitCode = 1 })
child.on('exit', code => { process.exitCode = code ?? 1 })
