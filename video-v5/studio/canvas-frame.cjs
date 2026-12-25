// Read a configuration, then render one requested timestamp per line.
// The renderer draws opaque frames. Keep stdout dedicated to RGBA bytes.
const { createCanvas } = require('@napi-rs/canvas')
const { createInterface } = require('node:readline')
const { once } = require('node:events')
const paint = require(process.argv[2])
async function serve() {
  let canvas, events
  for await (const line of createInterface({ input: process.stdin })) {
    const request = JSON.parse(line)
    if (!canvas) {
      canvas = createCanvas(...request.size)
      events = request.events
      continue
    }
    const ctx = canvas.getContext('2d')
    ctx.save()
    ctx.resetTransform()
    ctx.fillStyle = '#10101b'
    ctx.fillRect(0, 0, canvas.width, canvas.height)
    paint(ctx, request, events, canvas.width, canvas.height)
    ctx.restore()
    if (!process.stdout.write(canvas.data())) await once(process.stdout, 'drain')
  }
}
serve().catch(error => { console.error(error); process.exitCode = 1 })
