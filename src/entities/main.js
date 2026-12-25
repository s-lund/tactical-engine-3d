import * as THREE from 'three';
import { SpriteBillboard } from './entities/SpriteBillboard.js';
// import { IsometricCamera } from './controls/IsometricCamera.js'; (For later)

// 1. Basic Engine Setup
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 0.1, 1000);
const renderer = new THREE.WebGLRenderer({ antialias: false }); // No anti-aliasing for pixel art
renderer.setSize(window.innerWidth, window.innerHeight);
document.body.appendChild(renderer.domElement);

// Position camera for 30-degree isometric view
camera.position.set(10, 10, 10);
camera.lookAt(0, 0, 0);

// 2. Instantiate the Player Asset
const playerMage = new SpriteBillboard('assets/sprites/characters/player/mage/mage_spritesheet_2048x256.png', 0);
playerMage.mesh.position.set(0, 0, 0); // Place on the center grid tile
scene.add(playerMage.mesh);

// 3. The Render Loop
function animate() {
    requestAnimationFrame(animate);

    // Tell the mage to update her facing based on the current camera position
    playerMage.update(camera);
    
    renderer.render(scene, camera);
}

animate();