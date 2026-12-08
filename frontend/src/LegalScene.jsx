import { useEffect, useRef } from 'react'
import * as THREE from 'three'
import { gsap } from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'

gsap.registerPlugin(ScrollTrigger)

function addRod(group, start, end, radius, material) {
  const direction = new THREE.Vector3().subVectors(end, start)
  const rod = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, direction.length(), 14), material)
  rod.position.copy(start).add(end).multiplyScalar(0.5)
  rod.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), direction.normalize())
  group.add(rod)
}

function buildScalesMesh(gold, paleGold) {
  const scaleGroup = new THREE.Group()
  
  // Center pillar
  addRod(scaleGroup, new THREE.Vector3(0, -0.7, 0), new THREE.Vector3(0, 0.7, 0), 0.04, paleGold)
  // Cross arm
  addRod(scaleGroup, new THREE.Vector3(-0.78, 0.42, 0), new THREE.Vector3(0.78, 0.42, 0), 0.035, paleGold)
  // Top finial
  addRod(scaleGroup, new THREE.Vector3(0, 0.7, 0), new THREE.Vector3(0, 0.42, 0), 0.075, gold)

  // Two hanging bowls
  for (const side of [-1, 1]) {
    const x = side * 0.62
    addRod(scaleGroup, new THREE.Vector3(x, 0.4, 0), new THREE.Vector3(x - side * 0.16, -0.05, 0), 0.015, paleGold)
    addRod(scaleGroup, new THREE.Vector3(x, 0.4, 0), new THREE.Vector3(x + side * 0.14, -0.05, 0), 0.015, paleGold)
    const bowl = new THREE.Mesh(new THREE.SphereGeometry(0.26, 32, 20, 0, Math.PI * 2, 0, Math.PI * 0.5), gold)
    bowl.position.set(x, -0.06, 0)
    bowl.rotation.x = Math.PI
    bowl.scale.y = 0.75
    scaleGroup.add(bowl)
  }

  // Base foot
  const foot = new THREE.Mesh(new THREE.CylinderGeometry(0.46, 0.56, 0.15, 40), gold)
  foot.position.set(0, -0.75, 0)
  scaleGroup.add(foot)
  const footRim = new THREE.Mesh(new THREE.TorusGeometry(0.48, 0.022, 12, 60), paleGold)
  footRim.position.set(0, -0.68, 0)
  scaleGroup.add(footRim)

  return scaleGroup
}

export default function LegalScene() {
  const hostRef = useRef(null)

  useEffect(() => {
    const host = hostRef.current
    if (!host) return undefined

    let renderer
    try {
      renderer = new THREE.WebGLRenderer({ alpha: true, antialias: true, powerPreference: 'high-performance' })
    } catch {
      host.dataset.webgl = 'unavailable'
      return undefined
    }

    const scene = new THREE.Scene()
    const camera = new THREE.PerspectiveCamera(34, 1, 0.1, 40)
    camera.position.set(0, 0, 6.2)
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 1.6))
    renderer.outputColorSpace = THREE.SRGBColorSpace
    renderer.toneMapping = THREE.ACESFilmicToneMapping
    renderer.toneMappingExposure = 1.25
    renderer.domElement.setAttribute('aria-hidden', 'true')
    renderer.domElement.style.touchAction = 'pan-y'
    renderer.domElement.style.display = 'block'
    renderer.domElement.style.width = '100%'
    renderer.domElement.style.height = '100%'
    host.appendChild(renderer.domElement)

    const rig = new THREE.Group()
    scene.add(rig)

    // Ambient & Directional Lights for 360 3D illumination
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

    // Metallic Gold Materials
    const gold = new THREE.MeshStandardMaterial({ color: 0xf59e0b, metalness: 0.88, roughness: 0.18 })
    const paleGold = new THREE.MeshStandardMaterial({ color: 0xfde68a, metalness: 0.78, roughness: 0.2 })

    // Clean 360-Degree Dual Scales (No orbiting rings/circles)
    const frontScales = buildScalesMesh(gold, paleGold)
    frontScales.position.set(0, 0, 0.08)
    rig.add(frontScales)

    const backScales = buildScalesMesh(gold, paleGold)
    backScales.position.set(0, 0, -0.08)
    backScales.rotation.y = Math.PI
    rig.add(backScales)

    // Star / Light Particles around 3D Scene
    const starPositions = new Float32Array(110 * 3)
    for (let index = 0; index < starPositions.length; index += 3) {
      starPositions[index] = (Math.random() - 0.5) * 6.2
      starPositions[index + 1] = (Math.random() - 0.5) * 4.5
      starPositions[index + 2] = (Math.random() - 0.5) * 4.5
    }
    const starGeometry = new THREE.BufferGeometry()
    starGeometry.setAttribute('position', new THREE.BufferAttribute(starPositions, 3))
    const stars = new THREE.Points(starGeometry, new THREE.PointsMaterial({ color: 0xfbbf24, size: 0.022, transparent: true, opacity: 0.75 }))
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
      camera.position.z = width < 480 ? 7.2 : 6.2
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
      host.classList.add('scene-dragging')
    }
    const pointerMove = event => {
      if (!dragging) return
      rig.rotation.y += (event.clientX - previousX) * 0.01
      rig.rotation.x = THREE.MathUtils.clamp(rig.rotation.x + (event.clientY - previousY) * 0.007, -0.7, 0.7)
      previousX = event.clientX
      previousY = event.clientY
    }
    const pointerUp = () => {
      dragging = false
      host.classList.remove('scene-dragging')
    }
    renderer.domElement.addEventListener('pointerdown', pointerDown)
    renderer.domElement.addEventListener('pointermove', pointerMove)
    renderer.domElement.addEventListener('pointerup', pointerUp)
    renderer.domElement.addEventListener('pointercancel', pointerUp)

    const scrollMotion = gsap.to(rig.position, {
      y: -0.28,
      ease: 'none',
      scrollTrigger: { trigger: host, start: 'top bottom', end: 'bottom top', scrub: 0.8 },
    })
    gsap.fromTo(host, { autoAlpha: 0, y: 22, scale: 0.96 }, { autoAlpha: 1, y: 0, scale: 1, duration: 0.9, ease: 'power3.out' })

    // CLEAN CONTINUOUS 360-DEGREE ROTATION (Only Golden 3D Scales)
    const render = () => {
      const delta = Math.min(clock.getDelta(), 0.04)
      const elapsedTime = clock.getElapsedTime()
      if (!dragging) {
        rig.rotation.y += delta * 0.42 // Smooth 360-degree rotation
        rig.rotation.x = Math.sin(elapsedTime * 0.6) * 0.1 // Subtle 3D floating wobble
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
      scrollMotion.scrollTrigger?.kill()
      scrollMotion.kill()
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

  return <div className="legal-object" ref={hostRef} role="img" aria-label="Interactive 3D legal scales. Drag or watch it rotate 360 degrees." />
}