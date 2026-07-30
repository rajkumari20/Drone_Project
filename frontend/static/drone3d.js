/**
 * 🚁 AeroNav 3D Interactive Drone Flying Background
 * Powered by Three.js (WebGL)
 * Features:
 * - Fully 3D procedural quadcopter drone model with 4 spinning rotors & LED lights
 * - 2 Escort formation drones flying in wingman formation
 * - Interactive mouse flight control: drones tilt (roll/pitch) & steer towards cursor
 * - Holographic 3D flight grid terrain with dynamic scrolling wave motion
 * - Ambient 3D speed particle cloud drifting through space
 * - Interactive click effects: 3D waypoint marker drop & drone barrel-roll trick
 * - Interactive HUD toggle controls (Camera modes, Turbo mode, Visibility toggle)
 */

(function () {
  'use strict';

  // Wait for DOM
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init3DDroneBackground);
  } else {
    init3DDroneBackground();
  }

  function init3DDroneBackground() {
    // Ensure Three.js is loaded
    if (typeof THREE === 'undefined') {
      console.warn('Three.js not loaded. Loading from CDN...');
      const script = document.createElement('script');
      script.src = 'https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js';
      script.onload = () => setupScene();
      document.head.appendChild(script);
    } else {
      setupScene();
    }
  }

  function setupScene() {
    // 1. Create Canvas
    let canvas = document.getElementById('drone3d-canvas');
    if (!canvas) {
      canvas = document.createElement('canvas');
      canvas.id = 'drone3d-canvas';
      document.body.prepend(canvas);
    }

    // Apply strict backdrop styles
    canvas.style.position = 'fixed';
    canvas.style.top = '0';
    canvas.style.left = '0';
    canvas.style.width = '100vw';
    canvas.style.height = '100vh';
    canvas.style.zIndex = '-1';
    canvas.style.pointerEvents = 'none';
    canvas.style.background = 'transparent';

    // 2. Scene, Camera, Renderer
    const scene = new THREE.Scene();
    scene.fog = new THREE.FogExp2(0x0a0e27, 0.015);

    const camera = new THREE.PerspectiveCamera(
      60,
      window.innerWidth / window.innerHeight,
      0.1,
      1000
    );
    camera.position.set(0, 8, 22);
    camera.lookAt(0, 2, 0);

    const renderer = new THREE.WebGLRenderer({
      canvas: canvas,
      alpha: true,
      antialias: true,
      powerPreference: 'high-performance'
    });
    renderer.setSize(window.innerWidth, window.innerHeight);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;

    // 3. Lighting
    const ambientLight = new THREE.AmbientLight(0x223355, 1.2);
    scene.add(ambientLight);

    const dirLight = new THREE.DirectionalLight(0x00f0ff, 1.8);
    dirLight.position.set(20, 40, 20);
    scene.add(dirLight);

    const purpleLight = new THREE.PointLight(0x9d00ff, 2.5, 50);
    purpleLight.position.set(-15, 10, -10);
    scene.add(purpleLight);

    const cyanLight = new THREE.PointLight(0x00f0ff, 2.0, 40);
    cyanLight.position.set(15, 5, 10);
    scene.add(cyanLight);

    // 4. Procedural 3D Quadcopter Drone Builder
    function createQuadcopter(scale = 1, isLeader = true) {
      const droneGroup = new THREE.Group();
      droneGroup.scale.set(scale, scale, scale);

      // Central Body Fuselage
      const bodyGeo = new THREE.CylinderGeometry(0.8, 1.1, 0.4, 8);
      const bodyMat = new THREE.MeshStandardMaterial({
        color: 0x11162b,
        metalness: 0.85,
        roughness: 0.25,
      });
      const bodyMesh = new THREE.Mesh(bodyGeo, bodyMat);
      droneGroup.add(bodyMesh);

      // Top Dome Reactor
      const domeGeo = new THREE.SphereGeometry(0.5, 16, 12, 0, Math.PI * 2, 0, Math.PI * 0.5);
      const domeMat = new THREE.MeshBasicMaterial({
        color: isLeader ? 0x00f0ff : 0x9d00ff,
        wireframe: true
      });
      const domeMesh = new THREE.Mesh(domeGeo, domeMat);
      domeMesh.position.y = 0.2;
      droneGroup.add(domeMesh);

      // Core Glowing Orb Light
      const orbGeo = new THREE.SphereGeometry(0.3, 16, 16);
      const orbMat = new THREE.MeshBasicMaterial({
        color: isLeader ? 0x00f0ff : 0xff006e
      });
      const orbMesh = new THREE.Mesh(orbGeo, orbMat);
      orbMesh.position.y = 0.1;
      droneGroup.add(orbMesh);

      const dronePointLight = new THREE.PointLight(isLeader ? 0x00f0ff : 0xff006e, 1.5, 10);
      dronePointLight.position.y = 0.2;
      droneGroup.add(dronePointLight);

      // Front Camera Lens / Searchlight
      const camGeo = new THREE.ConeGeometry(0.25, 0.4, 8);
      camGeo.rotateX(Math.PI / 2);
      const camMat = new THREE.MeshStandardMaterial({ color: 0x00f0ff, metalness: 0.9, roughness: 0.1 });
      const camMesh = new THREE.Mesh(camGeo, camMat);
      camMesh.position.set(0, -0.1, 0.9);
      droneGroup.add(camMesh);

      // Searchlight Beam Cone
      const beamGeo = new THREE.ConeGeometry(1.2, 8, 16, 1, true);
      beamGeo.rotateX(-Math.PI / 2);
      const beamMat = new THREE.MeshBasicMaterial({
        color: 0x00f0ff,
        transparent: true,
        opacity: 0.15,
        side: THREE.DoubleSide
      });
      const beamMesh = new THREE.Mesh(beamGeo, beamMat);
      beamMesh.position.set(0, -0.2, 4.5);
      droneGroup.add(beamMesh);

      // 4 Arms & Rotors
      const armAngles = [Math.PI / 4, (3 * Math.PI) / 4, (5 * Math.PI) / 4, (7 * Math.PI) / 4];
      const armLength = 2.2;
      const propellers = [];

      armAngles.forEach((angle, idx) => {
        // Carbon Arm Bar
        const armGeo = new THREE.BoxGeometry(0.18, 0.12, armLength);
        const armMat = new THREE.MeshStandardMaterial({ color: 0x1f263d, metalness: 0.7, roughness: 0.3 });
        const armMesh = new THREE.Mesh(armGeo, armMat);
        armMesh.rotation.y = angle;
        droneGroup.add(armMesh);

        // Motor Housing at Arm End
        const motorX = Math.sin(angle) * (armLength * 0.48);
        const motorZ = Math.cos(angle) * (armLength * 0.48);

        const motorGeo = new THREE.CylinderGeometry(0.22, 0.22, 0.35, 12);
        const motorMat = new THREE.MeshStandardMaterial({ color: 0x0a0e27, metalness: 0.9, roughness: 0.1 });
        const motorMesh = new THREE.Mesh(motorGeo, motorMat);
        motorMesh.position.set(motorX, 0.1, motorZ);
        droneGroup.add(motorMesh);

        // Motor LED Ring Indicator (Front 2 = Cyan, Rear 2 = Purple/Pink)
        const isFront = idx < 2;
        const ledColor = isFront ? 0x00f0ff : 0x9d00ff;
        const ringGeo = new THREE.TorusGeometry(0.24, 0.04, 8, 16);
        ringGeo.rotateX(Math.PI / 2);
        const ringMat = new THREE.MeshBasicMaterial({ color: ledColor });
        const ringMesh = new THREE.Mesh(ringGeo, ringMat);
        ringMesh.position.set(motorX, 0.25, motorZ);
        droneGroup.add(ringMesh);

        // Propeller Rotor Hub & Blades
        const propGroup = new THREE.Group();
        propGroup.position.set(motorX, 0.32, motorZ);

        // Semi-transparent rotor disc blur
        const discGeo = new THREE.RingGeometry(0.1, 0.9, 16);
        discGeo.rotateX(-Math.PI / 2);
        const discMat = new THREE.MeshBasicMaterial({
          color: ledColor,
          transparent: true,
          opacity: 0.35,
          side: THREE.DoubleSide
        });
        const discMesh = new THREE.Mesh(discGeo, discMat);
        propGroup.add(discMesh);

        // 2 Propeller Blades
        const bladeGeo = new THREE.BoxGeometry(1.7, 0.02, 0.15);
        const bladeMat = new THREE.MeshStandardMaterial({ color: 0xe0e0ff, metalness: 0.5, roughness: 0.2 });
        const bladeMesh = new THREE.Mesh(bladeGeo, bladeMat);
        propGroup.add(bladeMesh);

        droneGroup.add(propGroup);
        propellers.push(propGroup);
      });

      return { mesh: droneGroup, propellers: propellers };
    }

    // Main Hero Leader Drone
    const mainDroneObj = createQuadcopter(1.2, true);
    const mainDrone = mainDroneObj.mesh;
    scene.add(mainDrone);

    // 2 Wingman Escort Drones
    const escort1Obj = createQuadcopter(0.65, false);
    const escort1 = escort1Obj.mesh;
    scene.add(escort1);

    const escort2Obj = createQuadcopter(0.65, false);
    const escort2 = escort2Obj.mesh;
    scene.add(escort2);

    // 5. 3D Dynamic Flight Grid & Terrain Matrix
    const gridHelper = new THREE.GridHelper(120, 40, 0x00f0ff, 0x1f2647);
    gridHelper.position.y = -8;
    gridHelper.material.transparent = true;
    gridHelper.material.opacity = 0.45;
    scene.add(gridHelper);

    // Pulsing Neon Floor Ring Target
    const targetRingGeo = new THREE.RingGeometry(1, 1.4, 32);
    targetRingGeo.rotateX(-Math.PI / 2);
    const targetRingMat = new THREE.MeshBasicMaterial({
      color: 0x00f0ff,
      side: THREE.DoubleSide,
      transparent: true,
      opacity: 0.6
    });
    const targetRing = new THREE.Mesh(targetRingGeo, targetRingMat);
    targetRing.position.y = -7.95;
    scene.add(targetRing);

    // 6. Atmospheric Speed Particles Cloud
    const particleCount = 400;
    const particleGeo = new THREE.BufferGeometry();
    const particlePositions = new Float32Array(particleCount * 3);
    const particleVelocities = [];

    for (let i = 0; i < particleCount; i++) {
      particlePositions[i * 3] = (Math.random() - 0.5) * 80;
      particlePositions[i * 3 + 1] = (Math.random() - 0.5) * 40;
      particlePositions[i * 3 + 2] = (Math.random() - 0.5) * 80;

      particleVelocities.push({
        z: 0.2 + Math.random() * 0.4,
        x: (Math.random() - 0.5) * 0.05
      });
    }

    particleGeo.setAttribute('position', new THREE.BufferAttribute(particlePositions, 3));
    const particleMat = new THREE.PointsMaterial({
      color: 0x00f0ff,
      size: 0.25,
      transparent: true,
      opacity: 0.6
    });
    const particleSystem = new THREE.Points(particleGeo, particleMat);
    scene.add(particleSystem);

    // 7. Dynamic Waypoint Marker System (Spawned on Mouse Click)
    const waypoints = [];
    function createWaypoint(x, z) {
      const wpGroup = new THREE.Group();
      wpGroup.position.set(x, -7.8, z);

      const beaconGeo = new THREE.CylinderGeometry(0.1, 0.8, 4, 16);
      const beaconMat = new THREE.MeshBasicMaterial({
        color: 0x00ff41,
        transparent: true,
        opacity: 0.4,
        wireframe: true
      });
      const beaconMesh = new THREE.Mesh(beaconGeo, beaconMat);
      beaconMesh.position.y = 2;
      wpGroup.add(beaconMesh);

      const ringGeo = new THREE.RingGeometry(0.5, 2.0, 32);
      ringGeo.rotateX(-Math.PI / 2);
      const ringMat = new THREE.MeshBasicMaterial({ color: 0x00ff41, transparent: true, opacity: 0.8, side: THREE.DoubleSide });
      const ringMesh = new THREE.Mesh(ringGeo, ringMat);
      wpGroup.add(ringMesh);

      scene.add(wpGroup);
      waypoints.push({ group: wpGroup, ring: ringMesh, time: 0 });

      if (waypoints.length > 5) {
        const oldWp = waypoints.shift();
        scene.remove(oldWp.group);
      }
    }

    // 8. Flight State Variables & Mouse Interaction
    let mouse = { x: 0, y: 0, targetX: 0, targetY: 0 };
    let cameraMode = 'CHASE'; // 'CHASE', 'OVERHEAD', 'ORBIT'
    let turboMode = false;
    let isTrickAnimation = false;
    let trickProgress = 0;

    window.addEventListener('mousemove', (e) => {
      mouse.x = (e.clientX / window.innerWidth) * 2 - 1;
      mouse.y = -(e.clientY / window.innerHeight) * 2 + 1;
    });

    window.addEventListener('click', (e) => {
      // Raycast to floor to place waypoint
      const raycaster = new THREE.Raycaster();
      const mouseVec = new THREE.Vector2(
        (e.clientX / window.innerWidth) * 2 - 1,
        -(e.clientY / window.innerHeight) * 2 + 1
      );
      raycaster.setFromCamera(mouseVec, camera);

      const floorPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 7.95);
      const targetPoint = new THREE.Vector3();
      raycaster.ray.intersectPlane(floorPlane, targetPoint);

      if (targetPoint) {
        createWaypoint(targetPoint.x, targetPoint.z);
      }

      // Trigger drone barrel roll trick
      if (!isTrickAnimation) {
        isTrickAnimation = true;
        trickProgress = 0;
      }
    });

    window.addEventListener('resize', () => {
      camera.aspect = window.innerWidth / window.innerHeight;
      camera.updateProjectionMatrix();
      renderer.setSize(window.innerWidth, window.innerHeight);
    });

    // Add HUD Overlay Controls to DOM
    createHUDControls();

    function createHUDControls() {
      const hudContainer = document.createElement('div');
      hudContainer.id = 'drone3d-hud';
      hudContainer.innerHTML = `
        <div style="position: fixed; bottom: 20px; right: 20px; z-index: 1000; display: flex; gap: 8px; background: rgba(15, 20, 25, 0.85); backdrop-filter: blur(10px); padding: 8px 14px; border-radius: 30px; border: 1px solid rgba(0, 240, 255, 0.3); box-shadow: 0 4px 20px rgba(0,0,0,0.5); font-family: sans-serif; font-size: 12px;">
          <button id="btn-3d-cam" style="background: transparent; color: #00f0ff; border: 1px solid rgba(0, 240, 255, 0.4); padding: 4px 10px; border-radius: 14px; cursor: pointer; font-weight: bold;">🎥 Camera: Chase</button>
          <button id="btn-3d-turbo" style="background: transparent; color: #00ff41; border: 1px solid rgba(0, 255, 65, 0.4); padding: 4px 10px; border-radius: 14px; cursor: pointer; font-weight: bold;">⚡ Turbo: OFF</button>
          <button id="btn-3d-toggle" style="background: transparent; color: #a0a0c0; border: 1px solid rgba(160, 160, 192, 0.4); padding: 4px 10px; border-radius: 14px; cursor: pointer; font-weight: bold;">👁️ 3D View</button>
        </div>
      `;
      document.body.appendChild(hudContainer);

      const btnCam = document.getElementById('btn-3d-cam');
      const btnTurbo = document.getElementById('btn-3d-turbo');
      const btnToggle = document.getElementById('btn-3d-toggle');

      btnCam.addEventListener('click', () => {
        if (cameraMode === 'CHASE') {
          cameraMode = 'OVERHEAD';
          btnCam.textContent = '🎥 Camera: Overhead';
        } else if (cameraMode === 'OVERHEAD') {
          cameraMode = 'ORBIT';
          btnCam.textContent = '🎥 Camera: Orbit';
        } else {
          cameraMode = 'CHASE';
          btnCam.textContent = '🎥 Camera: Chase';
        }
      });

      btnTurbo.addEventListener('click', () => {
        turboMode = !turboMode;
        btnTurbo.textContent = turboMode ? '⚡ Turbo: ON 🔥' : '⚡ Turbo: OFF';
        btnTurbo.style.color = turboMode ? '#ff006e' : '#00ff41';
      });

      let isVisible = true;
      btnToggle.addEventListener('click', () => {
        isVisible = !isVisible;
        canvas.style.display = isVisible ? 'block' : 'none';
        btnToggle.style.opacity = isVisible ? '1' : '0.5';
      });
    }

    // 9. Animation & Physics Flight Loop
    const clock = new THREE.Clock();

    function animate() {
      requestAnimationFrame(animate);
      const delta = clock.getDelta();
      const elapsedTime = clock.getElapsedTime();

      // Smooth mouse interpolation
      mouse.targetX += (mouse.x - mouse.targetX) * 0.05;
      mouse.targetY += (mouse.y - mouse.targetY) * 0.05;

      // Spin propeller blades at high velocity
      const propSpeed = (turboMode ? 0.8 : 0.4) + (isTrickAnimation ? 0.3 : 0);
      mainDroneObj.propellers.forEach(p => p.rotation.y += propSpeed);
      escort1Obj.propellers.forEach(p => p.rotation.y += propSpeed);
      escort2Obj.propellers.forEach(p => p.rotation.y += propSpeed);

      // Main Drone Flight Target Position
      const speedMultiplier = turboMode ? 1.8 : 1.0;
      const destX = mouse.targetX * 14 * speedMultiplier;
      const destY = 2 + mouse.targetY * 6 * speedMultiplier;
      const destZ = Math.sin(elapsedTime * 1.5) * 2;

      // Drone Position Spring Lerp
      mainDrone.position.x += (destX - mainDrone.position.x) * 0.06;
      mainDrone.position.y += (destY - mainDrone.position.y) * 0.06;
      mainDrone.position.z += (destZ - mainDrone.position.z) * 0.06;

      // Realistic Banking/Tilting Physics (Roll & Pitch)
      const moveVx = (destX - mainDrone.position.x);
      const moveVy = (destY - mainDrone.position.y);

      const targetRoll = -moveVx * 0.08;
      const targetPitch = moveVy * 0.08 + Math.sin(elapsedTime * 2) * 0.05;
      const targetYaw = moveVx * 0.03;

      // Acrobatic Barrel-Roll Trick Logic
      if (isTrickAnimation) {
        trickProgress += delta * 4;
        mainDrone.rotation.z = targetRoll + trickProgress * Math.PI * 2;
        if (trickProgress >= 1) {
          isTrickAnimation = false;
        }
      } else {
        mainDrone.rotation.z += (targetRoll - mainDrone.rotation.z) * 0.1;
      }

      mainDrone.rotation.x += (targetPitch - mainDrone.rotation.x) * 0.1;
      mainDrone.rotation.y += (targetYaw - mainDrone.rotation.y) * 0.1;

      // Escort Formation Flying Logic (Wingman Drones)
      const e1TargetX = mainDrone.position.x - 5;
      const e1TargetY = mainDrone.position.y + Math.sin(elapsedTime * 3) * 0.5 - 0.5;
      const e1TargetZ = mainDrone.position.z - 4;

      escort1.position.x += (e1TargetX - escort1.position.x) * 0.04;
      escort1.position.y += (e1TargetY - escort1.position.y) * 0.04;
      escort1.position.z += (e1TargetZ - escort1.position.z) * 0.04;
      escort1.rotation.z = mainDrone.rotation.z * 0.8;
      escort1.rotation.x = mainDrone.rotation.x * 0.8;

      const e2TargetX = mainDrone.position.x + 5;
      const e2TargetY = mainDrone.position.y + Math.cos(elapsedTime * 3) * 0.5 - 0.5;
      const e2TargetZ = mainDrone.position.z - 4;

      escort2.position.x += (e2TargetX - escort2.position.x) * 0.04;
      escort2.position.y += (e2TargetY - escort2.position.y) * 0.04;
      escort2.position.z += (e2TargetZ - escort2.position.z) * 0.04;
      escort2.rotation.z = mainDrone.rotation.z * 0.8;
      escort2.rotation.x = mainDrone.rotation.x * 0.8;

      // Target Floor Ring follows Main Drone Shadow
      targetRing.position.x = mainDrone.position.x;
      targetRing.position.z = mainDrone.position.z;
      targetRing.scale.setScalar(1 + Math.sin(elapsedTime * 4) * 0.2);

      // Scroll Terrain Grid to simulate continuous forward flight
      gridHelper.position.z = (elapsedTime * (turboMode ? 12 : 5)) % 3;

      // Animate Particles Cloud
      const positions = particleSystem.geometry.attributes.position.array;
      for (let i = 0; i < particleCount; i++) {
        positions[i * 3 + 2] += particleVelocities[i].z * (turboMode ? 2.5 : 1.0);
        positions[i * 3] += particleVelocities[i].x;

        // Reset particles that fly past screen
        if (positions[i * 3 + 2] > 30) {
          positions[i * 3 + 2] = -50;
          positions[i * 3] = (Math.random() - 0.5) * 80;
        }
      }
      particleSystem.geometry.attributes.position.needsUpdate = true;

      // Animate Waypoints
      for (let i = waypoints.length - 1; i >= 0; i--) {
        const wp = waypoints[i];
        wp.time += delta;
        wp.ring.rotation.z += delta * 2;
        wp.ring.scale.setScalar(1 + Math.sin(wp.time * 6) * 0.3);
      }

      // Camera Mode Controller
      if (cameraMode === 'CHASE') {
        const camTargetX = mainDrone.position.x * 0.4;
        const camTargetY = 8 + mainDrone.position.y * 0.2;
        const camTargetZ = 22;

        camera.position.x += (camTargetX - camera.position.x) * 0.05;
        camera.position.y += (camTargetY - camera.position.y) * 0.05;
        camera.position.z += (camTargetZ - camera.position.z) * 0.05;
        camera.lookAt(mainDrone.position.x * 0.5, mainDrone.position.y * 0.5, 0);
      } else if (cameraMode === 'OVERHEAD') {
        camera.position.set(0, 32, 2);
        camera.lookAt(0, 0, 0);
      } else if (cameraMode === 'ORBIT') {
        const orbitRadius = 25;
        camera.position.x = Math.sin(elapsedTime * 0.3) * orbitRadius;
        camera.position.z = Math.cos(elapsedTime * 0.3) * orbitRadius;
        camera.position.y = 12 + Math.sin(elapsedTime * 0.2) * 4;
        camera.lookAt(mainDrone.position);
      }

      renderer.render(scene, camera);
    }

    animate();
  }
})();
