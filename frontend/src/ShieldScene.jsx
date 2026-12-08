import { useEffect, useRef } from 'react'
import * as THREE from 'three'

export default function ShieldScene() {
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
    camera.position.set(0, 0, 5.5)
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6))
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.25
    host.appendChild(renderer.domElement)

    const rig = new THREE.Group()
    scene.add(rig)

    // Lighting
    scene.add(new THREE.HemisphereLight(0xfff5db, 0x0a101d, 2.8))
    const keyLight = new THREE.PointLight(0xf59e0b, 50, 15)
    keyLight.position.set(3, 3, 4)
    scene.add(keyLight)
    const fillLight = new THREE.PointLight(0x3b82f6, 35, 12)
    fillLight.position.set(-3, -2, 3)
    scene.add(fillLight)
    const backLight = new THREE.PointLight(0xfbbf24, 40, 12)
    backLight.position.set(0, 2, -4)
    scene.add(backLight)

    // Gold & Dark Metallic Materials
    const gold = new THREE.MeshStandardMaterial({ color: 0xf59e0b, metalness: 0.88, roughness: 0.18 })
    const paleGold = new THREE.MeshStandardMaterial({ color: 0xfde68a, metalness: 0.78, roughness: 0.2 })
    const darkMetal = new THREE.MeshStandardMaterial({ color: 0x121824, metalness: 0.6, roughness: 0.25 })

    // Create 3D Shield Shape
    const shieldShape = new THREE.Shape()
    shieldShape.moveTo(0, 0.95)
    shieldShape.quadraticCurveTo(0.7, 0.95, 0.75, 0.5)
    shieldShape.quadraticCurveTo(0.8, -0.2, 0, -0.95)
    shieldShape.quadraticCurveTo(-0.8, -0.2, -0.75, 0.5)
    shieldShape.quadraticCurveTo(-0.7, 0.95, 0, 0.95)

    const extrudeSettings = { depth: 0.12, bevelEnabled: true, bevelSegments: 6, steps: 2, bevelSize: 0.04, bevelThickness: 0.04 }
    
    // Front Shield
    const shieldGeometry = new THREE.ExtrudeGeometry(shieldShape, extrudeSettings)
    shieldGeometry.center()
    
    const shieldMesh = new THREE.Mesh(shieldGeometry, darkMetal)
    shieldMesh.position.set(0, 0, 0.05)
    rig.add(shieldMesh)

    const shieldRim = new THREE.Mesh(shieldGeometry, gold)
    shieldRim.scale.set(1.04, 1.04, 1.04)
    shieldRim.position.set(0, 0, 0.02)
    rig.add(shieldRim)

    // Back Shield (for 360-degree visibility)
    const backShieldMesh = new THREE.Mesh(shieldGeometry, darkMetal)
    backShieldMesh.position.set(0, 0, -0.05)
    backShieldMesh.rotation.y = Math.PI
    rig.add(backShieldMesh)

    const backShieldRim = new THREE.Mesh(shieldGeometry, gold)
    backShieldRim.scale.set(1.04, 1.04, 1.04)
    backShieldRim.position.set(0, 0, -0.02)
    backShieldRim.rotation.y = Math.PI
    rig.add(backShieldRim)

    // Star Emblem in Center of Shield
    const starShape = new THREE.Shape()
    const points = 5
    const outerRadius = 0.32
    const innerRadius = 0.14
    for (let i = 0; i < points * 2; i++) {
      const radius = i % 2 === 0 ? outerRadius : innerRadius
      const angle = (i * Math.PI) / points - Math.PI / 2
      const x = Math.cos(angle) * radius
      const y = Math.sin(angle) * radius
      if (i === 0) starShape.moveTo(x, y)
      else starShape.lineTo(x, y)
    }
    const starExtrude = new THREE.ExtrudeGeometry(starShape, { depth: 0.05, bevelEnabled: true, bevelSize: 0.015, bevelThickness: 0.015 })
    starExtrude.center()

    const frontStar = new THREE.Mesh(starExtrude, paleGold)
    frontStar.position.set(0, 0.05, 0.16)
    rig.add(frontStar)

    const backStar = new THREE.Mesh(starExtrude, paleGold)
    backStar.position.set(0, 0.05, -0.16)
    backStar.rotation.y = Math.PI
    rig.add(backStar)

    // Star / Light Particles around Shield
    const starPositions = new Float32Array(90 * 3)
    for (let index = 0; index < starPositions.length; index += 3) {
      starPositions[index] = (Math.random() - 0.5) * 5.8
      starPositions[index + 1] = (Math.random() - 0.5) * 4.2
      starPositions[index + 2] = (Math.random() - 0.5) * 4.2
    }
    const starGeometry = new THREE.BufferGeometry()
    starGeometry.setAttribute('position', new THREE.BufferAttribute(starPositions, 3))
    const stars = new THREE.Points(starGeometry, new THREE.PointsMaterial({ color: 0xfbbf24, size: 0.02, transparent: true, opacity: 0.75 }))
    scene.add(stars)

    const clock = new THREE.Clock()
    let frame = 0
    let dragging = false
    let previousX = 0
    let previousY = 0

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

    const pointerDown = event => {
      dragging = true
      previousX = event.clientX
      previousY = event.clientY
      renderer.domElement.setPointerCapture(event.pointerId)
    }
    const pointerMove = event => {
      if (!dragging) return
      rig.rotation.y += (event.clientX - previousX) * 0.01
      rig.rotation.x = THREE.MathUtils.clamp(rig.rotation.x + (event.clientY - previousY) * 0.007, -0.6, 0.6)
      previousX = event.clientX
      previousY = event.clientY
    }
    const pointerUp = () => {
      dragging = false
    }
    renderer.domElement.addEventListener('pointerdown', pointerDown)
    renderer.domElement.addEventListener('pointermove', pointerMove)
    renderer.domElement.addEventListener('pointerup', pointerUp)
    renderer.domElement.addEventListener('pointercancel', pointerUp)

    const render = () => {
      const delta = Math.min(clock.getDelta(), 0.04)
      const elapsedTime = clock.getElapsedTime()
      if (!dragging) {
        rig.rotation.y += delta * 0.4
        rig.rotation.x = Math.sin(elapsedTime * 0.5) * 0.09
      }
      stars.rotation.y += delta * 0.012
      renderer.render(scene, camera)
      frame = window.requestAnimationFrame(render)
    }
    render()

    return () => {
      window.cancelAnimationFrame(frame)
      observer.disconnect()
      renderer.domElement.removeEventListener('pointerdown', pointerDown)
      renderer.domElement.removeEventListener('pointermove', pointerMove)
      renderer.domElement.removeEventListener('pointerup', pointerUp)
      renderer.domElement.removeEventListener('pointercancel', pointerUp)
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

  return <div className="3d-shield-object" ref={hostRef} style={{ width: '100%', height: '100%', cursor: 'grab' }} role="img" aria-label="Interactive 3D Legal Security Shield" />
}

