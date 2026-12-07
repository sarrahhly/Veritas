import { useEffect } from 'react'
import { useThree } from '@react-three/fiber'

/**
 * Disposes Three.js geometries, materials, and textures on unmount without
 * calling gl.dispose() or scene.clear() prematurely during R3F teardown.
 */
export default function SceneCleanup() {
  const { gl, scene } = useThree()

  useEffect(() => {
    return () => {
      if (scene) {
        scene.traverse((obj) => {
          if (obj.geometry) {
            obj.geometry.dispose()
          }
          if (obj.material) {
            const materials = Array.isArray(obj.material) ? obj.material : [obj.material]
            materials.forEach((mat) => {
              if (!mat) return
              for (const key of Object.keys(mat)) {
                const value = mat[key]
                if (value && typeof value === 'object' && typeof value.dispose === 'function') {
                  value.dispose()
                }
              }
              if (typeof mat.dispose === 'function') {
                mat.dispose()
              }
            })
          }
        })
      }
      if (gl?.renderLists) {
        gl.renderLists.dispose()
      }
    }
  }, [gl, scene])

  return null
}
