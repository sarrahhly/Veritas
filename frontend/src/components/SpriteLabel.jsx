import { useMemo, useEffect } from 'react'
import * as THREE from 'three'

/**
 * Pure WebGL Sprite label rendered via an offscreen 2D canvas texture.
 * Avoids drei <Html> nested ReactDOM roots that trigger synchronous unmount
 * race conditions and DOM removeChild errors in React 19 during rapid navigation.
 */
export default function SpriteLabel({ text, position = [0, 0.55, 0], isSelected = false }) {
  const { texture, scale } = useMemo(() => {
    const canvas = document.createElement('canvas')
    const ctx = canvas.getContext('2d')
    const font = `${isSelected ? '700' : '600'} 22px "IBM Plex Mono", Consolas, monospace`
    ctx.font = font
    const metrics = ctx.measureText(text)
    const padX = 16
    const width = Math.max(64, Math.ceil(metrics.width + padX * 2))
    const height = 40

    canvas.width = width
    canvas.height = height

    // Paper-palette background & 1px ledger border
    ctx.fillStyle = isSelected ? '#1C1B19' : '#FAF7F0'
    ctx.fillRect(0, 0, width, height)
    ctx.strokeStyle = isSelected ? '#1C1B19' : '#B8B09F'
    ctx.lineWidth = 2
    ctx.strokeRect(1, 1, width - 2, height - 2)

    // Ink text
    ctx.font = font
    ctx.fillStyle = isSelected ? '#F1ECE0' : '#1C1B19'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.fillText(text, width / 2, height / 2 + 1)

    const tex = new THREE.CanvasTexture(canvas)
    tex.minFilter = THREE.LinearFilter
    tex.magFilter = THREE.LinearFilter
    tex.needsUpdate = true

    const worldHeight = 0.42
    const worldWidth = worldHeight * (width / height)
    return { texture: tex, scale: [worldWidth, worldHeight, 1] }
  }, [text, isSelected])

  useEffect(() => {
    return () => {
      texture?.dispose()
    }
  }, [texture])

  return (
    <sprite position={position} scale={scale}>
      <spriteMaterial map={texture} transparent depthTest={false} />
    </sprite>
  )
}
