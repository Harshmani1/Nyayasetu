import { useEffect, useRef } from 'react'
import * as THREE from 'three'

export default function GavelScene() {
  const hostRef = useRef(null)

  useEffect(() => {
    const host = hostRef.current
    if (!host) return undefined

    let renderer
    try {
      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, powerPreference: 'high-performance' })
    } catch {
      return undefined
    }

    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 40)
    camera.position.set(0, 0.05, 4.1) // Centered camera with optimal view distance
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6))
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.35
    host.appendChild(renderer.domElement)

    const rig = new THREE.Group()
    rig.scale.set(1.15, 1.15, 1.15) // Perfectly proportioned 3D Hammer
    rig.position.set(-0.15, 0.05, 0) // Shifted slightly to the left side
    scene.add(rig)

    // Brighter Premium Lighting
    scene.add(new THREE.HemisphereLight(0xfff8e7, 0x0a101d, 3.6))
    const keyLight = new THREE.PointLight(0xf59e0b, 65, 16)
    keyLight.position.set(3, 3, 4)
    scene.add(keyLight)
    const backLight = new THREE.PointLight(0xfbbf24, 45, 14)
    backLight.position.set(-3, 2, -3)
    scene.add(backLight)

    // Materials
    const goldMat = new THREE.MeshStandardMaterial({ color: 0xf59e0b, metalness: 0.9, roughness: 0.15 })
    const woodMat = new THREE.MeshStandardMaterial({ color: 0x4a2c11, metalness: 0.25, roughness: 0.35 })
    const darkMat = new THREE.MeshStandardMaterial({ color: 0x1f1412, metalness: 0.35, roughness: 0.25 })

    // Sound Block (Pedestal Base) - Positioned comfortably above the bottom edge
    const soundBlock = new THREE.Mesh(new THREE.CylinderGeometry(0.85, 0.95, 0.2, 40), woodMat)
    soundBlock.position.set(0, -0.45, 0)
    rig.add(soundBlock)

    const blockRing = new THREE.Mesh(new THREE.TorusGeometry(0.86, 0.025, 14, 60), goldMat)
    blockRing.position.set(0, -0.35, 0)
    blockRing.rotation.x = Math.PI / 2
    rig.add(blockRing)

    // Gavel Assembly
    const gavelGroup = new THREE.Group()
    gavelGroup.position.set(0, 0.1, 0)
    gavelGroup.rotation.z = -0.32
    gavelGroup.rotation.x = 0.22
    rig.add(gavelGroup)

    // Handle
    const handle = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.075, 1.4, 24), woodMat)
    handle.position.set(0, -0.2, 0)
    gavelGroup.add(handle)

    // Handle Gold Grip Ring
    const gripRing = new THREE.Mesh(new THREE.TorusGeometry(0.078, 0.016, 12, 30), goldMat)
    gripRing.position.set(0, -0.85, 0)
    gripRing.rotation.x = Math.PI / 2
    gavelGroup.add(gripRing)

    // Gavel Head (Horizontal Cylinder)
    const headGroup = new THREE.Group()
    headGroup.position.set(0, 0.5, 0)
    headGroup.rotation.z = Math.PI / 2
    gavelGroup.add(headGroup)

    const headCenter = new THREE.Mesh(new THREE.CylinderGeometry(0.24, 0.24, 0.7, 32), woodMat)
    headGroup.add(headCenter)

    // Gold Bands around Gavel Head
    for (const offset of [-0.16, 0.16]) {
      const band = new THREE.Mesh(new THREE.CylinderGeometry(0.245, 0.245, 0.13, 32), goldMat)
      band.position.set(0, offset, 0)
      headGroup.add(band)
    }

    // Gavel Head Ends
    for (const offset of [-0.38, 0.38]) {
      const cap = new THREE.Mesh(new THREE.CylinderGeometry(0.26, 0.22, 0.09, 32), darkMat)
      cap.position.set(0, offset, 0)
      headGroup.add(cap)
    }

    // Floating Particles
    const starPositions = new Float32Array(90 * 3)
    for (let index = 0; index < starPositions.length; index += 3) {
      starPositions[index] = (Math.random() - 0.5) * 5.5
      starPositions[index + 1] = (Math.random() - 0.5) * 4.0
      starPositions[index + 2] = (Math.random() - 0.5) * 4.0
    }
    const starGeometry = new THREE.BufferGeometry()
    starGeometry.setAttribute('position', new THREE.BufferAttribute(starPositions, 3))
    const stars = new THREE.Points(starGeometry, new THREE.PointsMaterial({ color: 0xfbbf24, size: 0.022, transparent: true, opacity: 0.8 }))
    scene.add(stars)

    const clock = new THREE.Clock()
    let frame = 0

    const resize = () => {
      const width = Math.max(1, host.clientWidth)
      const height = Math.max(1, host.clientHeight)
      camera.aspect = width / height
      camera.updateProjectionMatrix()
      renderer.setSize(width, height, false)
    }
    const observer = new ResizeObserver(resize)
    observer.observe(host)
    resize()

    // Smooth continuous auto-rotation & gentle bobbing motion (No manual drag)
    const render = () => {
      const delta = Math.min(clock.getDelta(), 0.04)
      const elapsedTime = clock.getElapsedTime()
      rig.rotation.y += delta * 0.55
      rig.rotation.x = Math.sin(elapsedTime * 0.8) * 0.1
      stars.rotation.y += delta * 0.012
      renderer.render(scene, camera)
      frame = window.requestAnimationFrame(render)
    }
    render()

    return () => {
      window.cancelAnimationFrame(frame)
      observer.disconnect()
      scene.traverse(object => {
        if (object.geometry) object.geometry.dispose()
        if (object.material) {
          const materials = Array.isArray(object.material) ? object.material : [object.material]
          materials.forEach(material => material.dispose())
        }
      })
      renderer.dispose()
      renderer.domElement.remove()
    }
  }, [])

  return <div className="3d-gavel-object" ref={hostRef} style={{ width: '100%', height: '100%', pointerEvents: 'none' }} role="img" aria-label="3D Judge Gavel" />
}
