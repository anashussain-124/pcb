# 3D Model HTML Generator for Sodal Tech PCB
import os
import json
from config import BOARD_WIDTH, BOARD_HEIGHT
from components import get_all_components, get_footprint
from placement import get_all_placements, get_placed_pads
from routing import get_tracks
from nets import get_net_connections

def generate_3d():
    print("Generating 3D model data...")
    
    # 1. Compile Component Data
    components_data = []
    components = get_all_components()
    placements = get_all_placements()
    
    for ref_des, comp_type, fp_name, val in components:
        if ref_des not in placements:
            continue
        (cx, cy), rot = placements[ref_des]
        fp = get_footprint(fp_name)
        if not fp:
            continue
            
        components_data.append({
            "ref_des": ref_des,
            "type": comp_type,
            "footprint": fp_name,
            "value": val,
            "x": cx,
            "y": cy,
            "rotation": rot,
            "body_w": fp.body_w,
            "body_h": fp.body_h,
            "drill": fp.drill,
            "pad_size": fp.pad_size,
            "pads": fp.pads
        })
        
    # 2. Compile Track Data
    tracks_data = []
    tracks = get_tracks()
    for net, layer, width, pts in tracks:
        tracks_data.append({
            "net": net,
            "layer": layer,
            "width": width,
            "pts": pts
        })
        
    # 3. Compile Pad Data (Absolute Coordinates)
    pads_data = []
    net_connections = get_net_connections()
    for ref_des, _, fp_name, _ in components:
        pads = get_placed_pads(ref_des)
        fp = get_footprint(fp_name)
        if not fp or not pads:
            continue
        for i, (x, y) in enumerate(pads):
            net = net_connections[ref_des][i]
            pads_data.append({
                "ref_des": ref_des,
                "pin": i + 1,
                "x": x,
                "y": y,
                "size": fp.pad_size,
                "shape": fp.pad_shape,
                "net": net
            })
            
    # Mounting holes coordinates
    m_pads = [(5.0, 5.0), (145.0, 5.0), (5.0, 95.0), (145.0, 95.0)]
    for i, (x, y) in enumerate(m_pads):
        pads_data.append({
            "ref_des": f"MH{i+1}",
            "pin": 1,
            "x": x,
            "y": y,
            "size": 4.2,
            "shape": "C",
            "net": "ISOLATED"
        })

    # Net colors (matching visualize_pcb.py)
    net_colors = {
        "R": "#ff3333", "Y": "#ff3333", "B": "#ff3333",
        "L": "#ff3333", "N": "#ff3333",
        "AC1": "#ff5555", "AC2": "#ff5555",
        "net_R4_C4": "#ff7777",
        "A": "#ffd700", "AA": "#ffd700",
        "net_R1_C1": "#ffd700", "net_R2_C2": "#ffd700", "net_R3_C3": "#ffd700",
        "net_R8_C7": "#ffd700", "net_R9_C8": "#ffd700", "net_R10_C9": "#ffd700",
        "F": "#ff8c00",
        "FF": "#1e90ff",
        "net_R6_C10": "#32cd32",
        "ISOLATED": "#888888"
    }

    # Output HTML template
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>3D PCB Model Viewer - Sodal Tech Motor Controller</title>
    <style>
        body {{
            margin: 0;
            padding: 0;
            overflow: hidden;
            background-color: #1a1d24;
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            color: #ffffff;
        }}
        #canvas-container {{
            width: 100vw;
            height: 100vh;
            display: block;
        }}
        #ui-panel {{
            position: absolute;
            top: 20px;
            left: 20px;
            background: rgba(26, 29, 36, 0.85);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 8px;
            padding: 15px;
            pointer-events: auto;
            backdrop-filter: blur(10px);
            max-width: 320px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.5);
        }}
        h1 {{
            font-size: 18px;
            margin-top: 0;
            margin-bottom: 5px;
            background: linear-gradient(45deg, #ffd700, #ff8c00);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-weight: 800;
        }}
        .subtitle {{
            font-size: 11px;
            color: #8a91a0;
            margin-bottom: 15px;
            text-transform: uppercase;
            letter-spacing: 1px;
        }}
        .control-group {{
            margin-bottom: 12px;
        }}
        label {{
            display: block;
            font-size: 12px;
            margin-bottom: 5px;
            color: #a0a6b2;
        }}
        button {{
            background: #2f3640;
            color: white;
            border: 1px solid #485460;
            padding: 8px 12px;
            border-radius: 4px;
            cursor: pointer;
            font-size: 12px;
            transition: all 0.2s;
            width: 100%;
            margin-bottom: 8px;
        }}
        button:hover {{
            background: #ffd700;
            color: #1a1d24;
            border-color: #ffd700;
            font-weight: bold;
        }}
        #info-box {{
            margin-top: 15px;
            padding-top: 15px;
            border-top: 1px solid rgba(255, 255, 255, 0.1);
            font-size: 13px;
            min-height: 50px;
        }}
        .label-bold {{
            font-weight: bold;
            color: #ffd700;
        }}
        #tooltip {{
            position: absolute;
            background: rgba(10, 12, 16, 0.95);
            border: 1px solid #ffd700;
            color: white;
            padding: 8px 12px;
            border-radius: 4px;
            font-size: 12px;
            pointer-events: none;
            display: none;
            box-shadow: 0 2px 10px rgba(0,0,0,0.5);
            z-index: 100;
        }}
        #legend {{
            position: absolute;
            bottom: 20px;
            right: 20px;
            background: rgba(26, 29, 36, 0.85);
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 8px;
            padding: 12px;
            backdrop-filter: blur(10px);
            font-size: 11px;
            box-shadow: 0 4px 20px rgba(0,0,0,0.5);
        }}
        .legend-item {{
            display: flex;
            align-items: center;
            margin-bottom: 6px;
        }}
        .legend-color {{
            width: 12px;
            height: 12px;
            border-radius: 3px;
            margin-right: 8px;
        }}
        #loading {{
            position: absolute;
            top: 50%;
            left: 50%;
            transform: translate(-50%, -50%);
            font-size: 20px;
            font-weight: bold;
            color: #ffd700;
            pointer-events: none;
            transition: opacity 0.5s;
        }}
    </style>
    <!-- Three.js and OrbitControls -->
    <script src="https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/controls/OrbitControls.js"></script>
</head>
<body>
    <div id="loading">Loading 3D Scene...</div>
    <div id="canvas-container"></div>
    
    <div id="ui-panel">
        <h1>Sodal Tech 3D PCB</h1>
        <div class="subtitle">Motor Controller Board</div>
        
        <div class="control-group">
            <button id="btn-top">View Top (Components)</button>
            <button id="btn-bottom">View Bottom (Solder Side)</button>
            <button id="btn-reset">Reset Camera</button>
            <button id="btn-explode">Toggle Exploded View</button>
        </div>
        
        <div id="info-box">
            Hover over any component or pad to inspect it.
        </div>
    </div>
    
    <div id="legend">
        <div class="legend-item"><div class="legend-color" style="background: #ff3333;"></div>AC Mains & Aux</div>
        <div class="legend-item"><div class="legend-color" style="background: #ffd700;"></div>Armature Loops</div>
        <div class="legend-item"><div class="legend-color" style="background: #ff8c00;"></div>Field DC+</div>
        <div class="legend-item"><div class="legend-color" style="background: #1e90ff;"></div>Field DC-</div>
        <div class="legend-item"><div class="legend-color" style="background: #32cd32;"></div>TVS & Snubbers</div>
    </div>
    
    <div id="tooltip"></div>

    <script>
        // Data injected from Python
        const boardData = {{ width: {BOARD_WIDTH}, height: {BOARD_HEIGHT}, thickness: 1.6 }};
        const componentsData = {json.dumps(components_data)};
        const tracksData = {json.dumps(tracks_data)};
        const padsData = {json.dumps(pads_data)};
        const netColors = {json.dumps(net_colors)};
        
        // Setup Three.js Scene
        const container = document.getElementById('canvas-container');
        const scene = new THREE.Scene();
        scene.background = new THREE.Color(0x13161c);
        scene.fog = new THREE.FogExp2(0x13161c, 0.003);
        
        // Camera
        const camera = new THREE.PerspectiveCamera(45, window.innerWidth / window.innerHeight, 1, 1000);
        camera.position.set(0, 120, 150);
        
        // Renderer
        const renderer = new THREE.WebGLRenderer({{ antialias: true, alpha: false }});
        renderer.setSize(window.innerWidth, window.innerHeight);
        renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
        renderer.shadowMap.enabled = true;
        renderer.shadowMap.type = THREE.PCFSoftShadowMap;
        container.appendChild(renderer.domElement);
        
        // Controls
        const controls = new THREE.OrbitControls(camera, renderer.domElement);
        controls.enableDamping = true;
        controls.dampingFactor = 0.05;
        controls.maxPolarAngle = Math.PI; // allow full rotation
        controls.minDistance = 20;
        controls.maxDistance = 400;
        
        // Lights
        const ambientLight = new THREE.AmbientLight(0xffffff, 0.4);
        scene.add(ambientLight);
        
        const dirLight1 = new THREE.DirectionalLight(0xffffff, 0.6);
        dirLight1.position.set(80, 150, 50);
        dirLight1.castShadow = true;
        dirLight1.shadow.mapSize.width = 2048;
        dirLight1.shadow.mapSize.height = 2048;
        dirLight1.shadow.camera.near = 10;
        dirLight1.shadow.camera.far = 300;
        const d = 100;
        dirLight1.shadow.camera.left = -d;
        dirLight1.shadow.camera.right = d;
        dirLight1.shadow.camera.top = d;
        dirLight1.shadow.camera.bottom = -d;
        dirLight1.shadow.bias = -0.0005;
        scene.add(dirLight1);
        
        const dirLight2 = new THREE.DirectionalLight(0xa5c9ff, 0.3); // cool fill light
        dirLight2.position.set(-80, -100, -50);
        scene.add(dirLight2);
        
        // Point light for shiny highlights
        const pointLight = new THREE.PointLight(0xffe6a3, 0.8, 150);
        pointLight.position.set(0, 50, 0);
        scene.add(pointLight);

        // Explode factor
        let explodeFactor = 0.0;
        let targetExplode = 0.0;
        
        // Materials Library
        const materials = {{
            board: new THREE.MeshStandardMaterial({{
                color: 0x183726,
                roughness: 0.35,
                metalness: 0.1,
                bumpScale: 0.05
            }}),
            boardSide: new THREE.MeshStandardMaterial({{
                color: 0x142b1e,
                roughness: 0.8,
                metalness: 0.05
            }}),
            pad: new THREE.MeshStandardMaterial({{
                color: 0xe5c158,
                roughness: 0.2,
                metalness: 0.9
            }}),
            lead: new THREE.MeshStandardMaterial({{
                color: 0xcccccc,
                roughness: 0.25,
                metalness: 0.95
            }}),
            glass: new THREE.MeshPhysicalMaterial({{
                color: 0xffffff,
                transparent: true,
                opacity: 0.3,
                roughness: 0.1,
                metalness: 0.1,
                transmission: 0.9,
                ior: 1.5
            }}),
            plasticBlack: new THREE.MeshStandardMaterial({{
                color: 0x1a1a1a,
                roughness: 0.5,
                metalness: 0.1
            }}),
            plasticGreen: new THREE.MeshStandardMaterial({{
                color: 0x24543b,
                roughness: 0.4,
                metalness: 0.15
            }}),
            metalBrass: new THREE.MeshStandardMaterial({{
                color: 0xd4af37,
                roughness: 0.3,
                metalness: 0.9
            }}),
            diodeBody: new THREE.MeshStandardMaterial({{
                color: 0x1f1f1f,
                roughness: 0.4,
                metalness: 0.2
            }}),
            orangeMov: new THREE.MeshStandardMaterial({{
                color: 0xff8c00,
                roughness: 0.6,
                metalness: 0.1
            }})
        }};

        // Main groups
        const boardGroup = new THREE.Group();
        const componentsGroup = new THREE.Group();
        const tracksGroup = new THREE.Group();
        scene.add(boardGroup);
        scene.add(componentsGroup);
        scene.add(tracksGroup);
        
        // Offset helpers to map PCB coords (0..150, 0..100) to Three.js centered (-75..75, -50..50)
        function getLocalCoords(x, y, zOffset = 0) {{
            const tx = x - boardData.width / 2;
            const tz = (boardData.height - y) - boardData.height / 2; // Flip Y for 3D space
            return new THREE.Vector3(tx, zOffset, tz);
        }}

        // --- Build Board Substrate ---
        const boardGeo = new THREE.BoxGeometry(boardData.width, boardData.thickness, boardData.height);
        // Apply different material to sides vs top/bottom if desired (we just use standard green mesh)
        const boardMesh = new THREE.Mesh(boardGeo, materials.board);
        boardMesh.receiveShadow = true;
        boardMesh.castShadow = true;
        boardGroup.add(boardMesh);

        // --- Build Pads ---
        const padMaterial = materials.pad;
        const padGeo = new THREE.CylinderGeometry(1.5, 1.5, 0.05, 16);
        const sqPadGeo = new THREE.BoxGeometry(3.0, 0.05, 3.0);
        
        const interactiveObjects = []; // raycast targets

        padsData.forEach(p => {{
            const pos = getLocalCoords(p.x, p.y);
            const isSquare = p.ref_des === "TB1" && p.pin === 1;
            
            // Top Pad
            const padTop = new THREE.Mesh(isSquare ? sqPadGeo : padGeo, padMaterial);
            padTop.position.copy(pos);
            padTop.position.y = boardData.thickness/2 + 0.025;
            boardGroup.add(padTop);
            
            // Bottom Pad
            const padBot = new THREE.Mesh(isSquare ? sqPadGeo : padGeo, padMaterial);
            padBot.position.copy(pos);
            padBot.position.y = -boardData.thickness/2 - 0.025;
            boardGroup.add(padBot);
            
            // Add a drill hole mesh (dark cylinder) inside the pad
            const drillGeo = new THREE.CylinderGeometry(0.6, 0.6, boardData.thickness + 0.1, 12);
            const drillMesh = new THREE.Mesh(drillGeo, new THREE.MeshBasicMaterial({{color: 0x070b09}}));
            drillMesh.position.copy(pos);
            boardGroup.add(drillMesh);
            
            // Add pad visual data for raycasting
            padTop.userData = {{
                type: "Pad",
                ref_des: p.ref_des,
                pin: p.pin,
                net: p.net,
                x: p.x,
                y: p.y
            }};
            interactiveObjects.push(padTop);
        }});

        // --- Build Tracks ---
        tracksData.forEach(t => {{
            const pts = t.pts;
            const color = new THREE.Color(netColors[t.net] || "#ffd700");
            const trackMat = new THREE.MeshStandardMaterial({{
                color: color,
                roughness: 0.3,
                metalness: 0.7,
                flatShading: true
            }});
            
            const isTop = t.layer === "F.Cu";
            const h = isTop ? boardData.thickness/2 + 0.03 : -boardData.thickness/2 - 0.03;
            
            for(let i=0; i<pts.length-1; i++) {{
                const p1 = getLocalCoords(pts[i][0], pts[i][1], h);
                const p2 = getLocalCoords(pts[i+1][0], pts[i+1][1], h);
                
                const dist = p1.distanceTo(p2);
                if(dist < 0.01) continue;
                
                // Track geometry as a rectangular ribbon or cylinder
                const trackWidth = t.width;
                const segGeo = new THREE.BoxGeometry(trackWidth, 0.06, dist);
                const segMesh = new THREE.Mesh(segGeo, trackMat);
                
                // Position at center of segment
                segMesh.position.copy(p1).add(p2).multiplyScalar(0.5);
                
                // Align to direction
                const dir = new THREE.Vector3().subVectors(p2, p1).normalize();
                const alignMatrix = new THREE.Matrix4().lookAt(p1, p2, new THREE.Vector3(0,1,0));
                segMesh.rotation.setFromRotationMatrix(alignMatrix);
                
                tracksGroup.add(segMesh);
            }}
        }});

        // --- Helper to create 3D text textures for component labels ---
        function createLabelTexture(text, bgColor = "#1e90ff", textColor = "#ffffff") {{
            const canvas = document.createElement('canvas');
            canvas.width = 128;
            canvas.height = 64;
            const ctx = canvas.getContext('2d');
            ctx.fillStyle = bgColor;
            ctx.fillRect(0, 0, canvas.width, canvas.height);
            ctx.fillStyle = textColor;
            ctx.font = 'bold 24px Arial';
            ctx.textAlign = 'center';
            ctx.textBaseline = 'middle';
            ctx.fillText(text, canvas.width/2, canvas.height/2);
            
            const texture = new THREE.CanvasTexture(canvas);
            return new THREE.MeshStandardMaterial({{
                map: texture,
                roughness: 0.4,
                metalness: 0.1
            }});
        }}

        // --- Build 3D Component Models ---
        componentsData.forEach(c => {{
            const compGroup = new THREE.Group();
            // Centered position
            const pos = getLocalCoords(c.x, c.y);
            compGroup.position.copy(pos);
            compGroup.position.y = boardData.thickness/2; // rest on top layer
            
            // Apply rotation (Three.js rotation is around Y axis, convert from counter-clockwise degrees)
            compGroup.rotation.y = THREE.MathUtils.degToRad(c.rotation);
            
            // Store component data
            compGroup.userData = {{
                type: "Component",
                ref_des: c.ref_des,
                value: c.value,
                footprint: c.footprint,
                desc: c.type
            }};
            
            let modelMesh = null;
            
            // Build geometry based on footprint
            if (c.footprint === "CAP_FF06") {{
                // Blue Film Capacitor
                const w = c.body_w;
                const h = c.body_h;
                const capHeight = 10.0;
                
                const capGeo = new THREE.BoxGeometry(w, capHeight, h);
                const capMats = [
                    new THREE.MeshStandardMaterial({{color: 0x1876d2, roughness: 0.2}}), // +x
                    new THREE.MeshStandardMaterial({{color: 0x1876d2, roughness: 0.2}}), // -x
                    createLabelTexture("0.1µF", "#1e90ff", "#ffffff"),                   // +y (top)
                    new THREE.MeshStandardMaterial({{color: 0x1876d2, roughness: 0.2}}), // -y (bottom)
                    new THREE.MeshStandardMaterial({{color: 0x1876d2, roughness: 0.2}}), // +z
                    new THREE.MeshStandardMaterial({{color: 0x1876d2, roughness: 0.2}})  // -z
                ];
                
                modelMesh = new THREE.Mesh(capGeo, capMats);
                modelMesh.position.y = capHeight / 2;
                modelMesh.castShadow = true;
                modelMesh.receiveShadow = true;
                compGroup.add(modelMesh);
                
                // Silver wire leads down to the board
                const lead1Geo = new THREE.CylinderGeometry(0.4, 0.4, capHeight/2 + 2, 8);
                const l1 = new THREE.Mesh(lead1Geo, materials.lead);
                l1.position.set(-7.5, 0, 0);
                compGroup.add(l1);
                
                const l2 = l1.clone();
                l2.position.x = 7.5;
                compGroup.add(l2);
                
            }} else if (c.footprint === "RES_MEGA_5W") {{
                // Brown Ceramic Snubber Resistor (Cylinder body)
                const bodyLen = 16.0;
                const bodyRad = 2.5;
                const resGeo = new THREE.CylinderGeometry(bodyRad, bodyRad, bodyLen, 16);
                const resMat = new THREE.MeshStandardMaterial({{color: 0xc68a4c, roughness: 0.6}}); // brown
                
                modelMesh = new THREE.Mesh(resGeo, resMat);
                modelMesh.rotation.z = Math.PI / 2; // lie horizontal along X
                modelMesh.position.y = bodyRad + 1.5; // elevate slightly
                modelMesh.castShadow = true;
                compGroup.add(modelMesh);
                
                // Color bands rings (stripes)
                const stripeGeo = new THREE.CylinderGeometry(bodyRad+0.05, bodyRad+0.05, 0.6, 16);
                
                const band1 = new THREE.Mesh(stripeGeo, new THREE.MeshBasicMaterial({{color: 0x8b4513}})); // Brown
                band1.position.set(-4, bodyRad + 1.5, 0);
                band1.rotation.z = Math.PI / 2;
                compGroup.add(band1);
                
                const band2 = new THREE.Mesh(stripeGeo, new THREE.MeshBasicMaterial({{color: 0x000000}})); // Black
                band2.position.set(-1, bodyRad + 1.5, 0);
                band2.rotation.z = Math.PI / 2;
                compGroup.add(band2);
                
                const band3 = new THREE.Mesh(stripeGeo, new THREE.MeshBasicMaterial({{color: 0x8b4513}})); // Brown
                band3.position.set(2, bodyRad + 1.5, 0);
                band3.rotation.z = Math.PI / 2;
                compGroup.add(band3);
                
                const band4 = new THREE.Mesh(stripeGeo, new THREE.MeshBasicMaterial({{color: 0xffd700}})); // Gold
                band4.position.set(5, bodyRad + 1.5, 0);
                band4.rotation.z = Math.PI / 2;
                compGroup.add(band4);
                
                // Metal leads extending from resistor to board pads (U-shape)
                const leadMat = materials.lead;
                
                // Left lead horizontal
                const hLeadL = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, 4.5, 8), leadMat);
                hLeadL.rotation.z = Math.PI / 2;
                hLeadL.position.set(-10.25, bodyRad + 1.5, 0);
                compGroup.add(hLeadL);
                
                // Left lead vertical going down
                const vLeadL = new THREE.Mesh(new THREE.CylinderGeometry(0.3, 0.3, bodyRad + 2.0, 8), leadMat);
                vLeadL.position.set(-12.5, (bodyRad + 2.0)/2 - 0.5, 0);
                compGroup.add(vLeadL);
                
                // Right lead horizontal
                const hLeadR = hLeadL.clone();
                hLeadR.position.x = 10.25;
                compGroup.add(hLeadR);
                
                // Right lead vertical
                const vLeadR = vLeadL.clone();
                vLeadR.position.x = 12.5;
                compGroup.add(vLeadR);
                
            }} else if (c.footprint === "RES_POWER_10W") {{
                // Large White/Beige Rectangular Ceramic Power Resistor
                const w = c.body_w; // 25
                const h = c.body_h; // 9
                const thick = 9.0;
                
                const pResGeo = new THREE.BoxGeometry(w, thick, h);
                const pResMats = [
                    new THREE.MeshStandardMaterial({{color: 0xdcdde1, roughness: 0.6}}),
                    new THREE.MeshStandardMaterial({{color: 0xdcdde1, roughness: 0.6}}),
                    createLabelTexture("100E 10W", "#f5f6fa", "#2f3640"), // White base, dark grey text
                    new THREE.MeshStandardMaterial({{color: 0xdcdde1, roughness: 0.6}}),
                    new THREE.MeshStandardMaterial({{color: 0xdcdde1, roughness: 0.6}}),
                    new THREE.MeshStandardMaterial({{color: 0xdcdde1, roughness: 0.6}})
                ];
                
                modelMesh = new THREE.Mesh(pResGeo, pResMats);
                modelMesh.position.y = thick/2 + 2.0; // elevated slightly on leads
                modelMesh.castShadow = true;
                compGroup.add(modelMesh);
                
                // Metal leads
                const leadMat = materials.lead;
                
                // Horizontal left lead
                const hl = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.5, 2.5, 8), leadMat);
                hl.rotation.z = Math.PI/2;
                hl.position.set(-13.75, thick/2 + 2.0, 0);
                compGroup.add(hl);
                
                // Vertical left lead
                const vl = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.5, thick/2 + 2.5, 8), leadMat);
                vl.position.set(-15.0, (thick/2 + 2.5)/2 - 0.5, 0);
                compGroup.add(vl);
                
                // Horizontal right lead
                const hr = hl.clone();
                hr.position.x = 13.75;
                compGroup.add(hr);
                
                // Vertical right lead
                const vr = vl.clone();
                vr.position.x = 15.0;
                compGroup.add(vr);
                
            }} else if (c.footprint === "DIODE_6A") {{
                // Black Rectifier Diode (6A10)
                const bodyLen = 10.0;
                const bodyRad = 3.0;
                
                const dGeo = new THREE.CylinderGeometry(bodyRad, bodyRad, bodyLen, 16);
                modelMesh = new THREE.Mesh(dGeo, materials.diodeBody);
                modelMesh.rotation.z = Math.PI/2;
                modelMesh.position.y = bodyRad + 1.0;
                modelMesh.castShadow = true;
                compGroup.add(modelMesh);
                
                // Silver cathode stripe (band) near the positive side (pin 1 is cathode)
                // Pin 0 is anode (-7.5), Pin 1 is cathode (+7.5)
                const stripeGeo = new THREE.CylinderGeometry(bodyRad+0.05, bodyRad+0.05, 0.8, 16);
                const stripe = new THREE.Mesh(stripeGeo, new THREE.MeshBasicMaterial({{color: 0xdddddd}}));
                stripe.rotation.z = Math.PI/2;
                stripe.position.set(3.5, bodyRad + 1.0, 0);
                compGroup.add(stripe);
                
                // Wire leads (silver)
                const leadMat = materials.lead;
                
                // Left lead
                const hl = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 2.5, 8), leadMat);
                hl.rotation.z = Math.PI/2;
                hl.position.set(-6.25, bodyRad + 1.0, 0);
                compGroup.add(hl);
                const vl = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, bodyRad + 1.5, 8), leadMat);
                vl.position.set(-7.5, (bodyRad + 1.5)/2 - 0.5, 0);
                compGroup.add(vl);
                
                // Right lead
                const hr = hl.clone();
                hr.position.x = 6.25;
                compGroup.add(hr);
                const vr = vl.clone();
                vr.position.x = 7.5;
                compGroup.add(vr);
                
            }} else if (c.footprint === "FUSE_HOLDER") {{
                // Glass Fuse and Black Fuse Clips
                const fuseLen = 20.0;
                const endCapLen = 3.0;
                
                // Left Clip
                const clipGeo = new THREE.BoxGeometry(4, 7, 7);
                const clipL = new THREE.Mesh(clipGeo, materials.plasticBlack);
                clipL.position.set(-11.25, 3.5, 0);
                clipL.castShadow = true;
                compGroup.add(clipL);
                
                // Right Clip
                const clipR = clipL.clone();
                clipR.position.x = 11.25;
                compGroup.add(clipR);
                
                // Fuse caps
                const capGeo = new THREE.CylinderGeometry(2.5, 2.5, endCapLen, 16);
                const capL = new THREE.Mesh(capGeo, materials.lead);
                capL.rotation.z = Math.PI/2;
                capL.position.set(-fuseLen/2 + endCapLen/2, 3.5, 0);
                compGroup.add(capL);
                
                const capR = capL.clone();
                capR.position.x = fuseLen/2 - endCapLen/2;
                compGroup.add(capR);
                
                // Glass body
                const glassLen = fuseLen - (endCapLen * 2);
                const glassGeo = new THREE.CylinderGeometry(2.4, 2.4, glassLen, 16);
                const glassMesh = new THREE.Mesh(glassGeo, materials.glass);
                glassMesh.rotation.z = Math.PI/2;
                glassMesh.position.set(0, 3.5, 0);
                compGroup.add(glassMesh);
                
                // Fuse element wire inside
                const wireGeo = new THREE.CylinderGeometry(0.1, 0.1, glassLen, 8);
                const wireMesh = new THREE.Mesh(wireGeo, new THREE.MeshBasicMaterial({{color: 0x999999}}));
                wireMesh.rotation.z = Math.PI/2;
                wireMesh.position.set(0, 3.5, 0);
                compGroup.add(wireMesh);
                
            }} else if (c.footprint === "MOV_14D") {{
                // Orange Disk Metal Oxide Varistor (MOV)
                // Stands vertically, so rotate cylinder around X
                const discRad = 7.0;
                const discThick = 2.5;
                const movGeo = new THREE.CylinderGeometry(discRad, discRad, discThick, 24);
                modelMesh = new THREE.Mesh(movGeo, materials.orangeMov);
                modelMesh.rotation.x = Math.PI/2;
                modelMesh.position.y = discRad + 1.0;
                modelMesh.castShadow = true;
                compGroup.add(modelMesh);
                
                // Silver wires going straight down
                const leadMat = materials.lead;
                const l1 = new THREE.Mesh(new THREE.CylinderGeometry(0.35, 0.35, discRad + 1.5, 8), leadMat);
                l1.position.set(-3.75, (discRad+1.5)/2 - 0.5, 0);
                compGroup.add(l1);
                
                const l2 = l1.clone();
                l2.position.x = 3.75;
                compGroup.add(l2);
                
            }} else if (c.footprint === "TVS_AXIAL") {{
                // Black TVS Diode (Similar to standard diode but with double white stripes)
                const bodyLen = 10.0;
                const bodyRad = 3.0;
                
                const dGeo = new THREE.CylinderGeometry(bodyRad, bodyRad, bodyLen, 16);
                modelMesh = new THREE.Mesh(dGeo, materials.diodeBody);
                modelMesh.rotation.z = Math.PI/2;
                modelMesh.position.y = bodyRad + 1.0;
                modelMesh.castShadow = true;
                compGroup.add(modelMesh);
                
                // Bidirectional TVS has two stripes
                const stripeGeo = new THREE.CylinderGeometry(bodyRad+0.05, bodyRad+0.05, 0.5, 16);
                const whiteMat = new THREE.MeshBasicMaterial({{color: 0xffffff}});
                
                const stripe1 = new THREE.Mesh(stripeGeo, whiteMat);
                stripe1.rotation.z = Math.PI/2;
                stripe1.position.set(-2.0, bodyRad + 1.0, 0);
                compGroup.add(stripe1);
                
                const stripe2 = stripe1.clone();
                stripe2.position.x = 2.0;
                compGroup.add(stripe2);
                
                // Leads
                const leadMat = materials.lead;
                const hl = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 2.5, 8), leadMat);
                hl.rotation.z = Math.PI/2;
                hl.position.set(-6.25, bodyRad + 1.0, 0);
                compGroup.add(hl);
                const vl = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, bodyRad + 1.5, 8), leadMat);
                vl.position.set(-7.5, (bodyRad + 1.5)/2 - 0.5, 0);
                compGroup.add(vl);
                
                const hr = hl.clone();
                hr.position.x = 6.25;
                compGroup.add(hr);
                const vr = vl.clone();
                vr.position.x = 7.5;
                compGroup.add(vr);
                
            }} else if (c.footprint === "TERM_BLOCK_9P") {{
                // Large Green Terminal Block
                const w = c.body_w; // 95
                const h = c.body_h; // 12
                const blockHeight = 15.0;
                
                const blockGeo = new THREE.BoxGeometry(w, blockHeight, h);
                modelMesh = new THREE.Mesh(blockGeo, materials.plasticGreen);
                modelMesh.position.y = blockHeight/2;
                modelMesh.castShadow = true;
                modelMesh.receiveShadow = true;
                compGroup.add(modelMesh);
                
                // Add 9 screw terminals on top
                for(let i=0; i<9; i++) {{
                    const cx_pin = (i - 4) * 10.16;
                    
                    // Metal screw cylinder
                    const screwGeo = new THREE.CylinderGeometry(2.5, 2.5, 1.0, 16);
                    const screw = new THREE.Mesh(screwGeo, materials.metalBrass);
                    screw.position.set(cx_pin, blockHeight/2 + 0.5, -1.0);
                    compGroup.add(screw);
                    
                    // Screw slot line (thin dark block)
                    const slotGeo = new THREE.BoxGeometry(4.0, 0.1, 0.6);
                    const slot = new THREE.Mesh(slotGeo, materials.plasticBlack);
                    slot.position.set(cx_pin, blockHeight/2 + 1.05, -1.0);
                    slot.rotation.y = (i * 45) * Math.PI / 180; // random angles for screws
                    compGroup.add(slot);
                    
                    // Wire entries on front side (holes)
                    const entryGeo = new THREE.BoxGeometry(6.0, 5.0, 1.0);
                    const entry = new THREE.Mesh(entryGeo, materials.plasticBlack);
                    entry.position.set(cx_pin, 4.0, h/2 + 0.05);
                    compGroup.add(entry);
                }}
            }}
            
            // Set user data on the main group and all its children for raycaster traversal
            compGroup.traverse(child => {{
                child.userData = compGroup.userData;
            }});
            
            componentsGroup.add(compGroup);
        }});

        // Hide loading
        document.getElementById('loading').style.opacity = 0;
        setTimeout(() => {{
            document.getElementById('loading').style.display = 'none';
        }}, 500);

        // Exploded View Update
        function updateExplodedView() {{
            componentsGroup.position.y = explodeFactor * 30.0;
        }}

        // Raycasting for Interactivity
        const raycaster = new THREE.Raycaster();
        const mouse = new THREE.Vector2();
        const tooltip = document.getElementById('tooltip');
        const infoBox = document.getElementById('info-box');
        let hoveredObj = null;
        let originalColor = null;

        window.addEventListener('mousemove', (event) => {{
            mouse.x = (event.clientX / window.innerWidth) * 2 - 1;
            mouse.y = -(event.clientY / window.innerHeight) * 2 + 1;
            
            raycaster.setFromCamera(mouse, camera);
            // Traverse components and pads
            const targets = [];
            componentsGroup.traverse(child => {{
                if (child.isMesh) targets.push(child);
            }});
            interactiveObjects.forEach(obj => targets.push(obj));
            
            const intersects = raycaster.intersectObjects(targets);
            
            if (intersects.length > 0) {{
                const hit = intersects[0].object;
                const data = hit.userData;
                
                if (hoveredObj !== hit) {{
                    // Reset previous hover highlight
                    if (hoveredObj && hoveredObj.material && hoveredObj.material.emissive) {{
                        hoveredObj.material.emissive.setHex(0x000000);
                    }}
                    
                    hoveredObj = hit;
                    
                    // Highlight hovered item (reddish/gold glow)
                    if (hoveredObj.material && hoveredObj.material.emissive) {{
                        hoveredObj.material.emissive.setHex(0x332600);
                    }}
                    
                    // Show Tooltip & Info
                    if(data.type === "Component") {{
                        tooltip.style.display = 'block';
                        tooltip.innerHTML = `<b style="color:#ffd700;">${{data.ref_des}}</b>: ${{data.value}}<br><span style="color:#8a91a0;font-size:10px;">${{data.footprint}}</span>`;
                        
                        infoBox.innerHTML = `
                            <span class="label-bold">Designator:</span> ${{data.ref_des}}<br>
                            <span class="label-bold">Type:</span> ${{data.desc}}<br>
                            <span class="label-bold">Value:</span> ${{data.value}}<br>
                            <span class="label-bold">Footprint:</span> ${{data.footprint}}
                        `;
                    }} else if(data.type === "Pad") {{
                        tooltip.style.display = 'block';
                        tooltip.innerHTML = `<b style="color:#ffd700;">${{data.ref_des}} Pin ${{data.pin}}</b><br>Net: <span style="color:#ff8c00;">${{data.net}}</span>`;
                        
                        infoBox.innerHTML = `
                            <span class="label-bold">Pad:</span> ${{data.ref_des}} Pin ${{data.pin}}<br>
                            <span class="label-bold">Net Connection:</span> ${{data.net}}<br>
                            <span class="label-bold">Position:</span> (${{data.x.toFixed(2)}}mm, ${{data.y.toFixed(2)}}mm)
                        `;
                    }}
                }}
                
                // Position tooltip
                tooltip.style.left = (event.clientX + 15) + 'px';
                tooltip.style.top = (event.clientY + 15) + 'px';
            }} else {{
                // Hide tooltip, reset colors
                tooltip.style.display = 'none';
                if (hoveredObj && hoveredObj.material && hoveredObj.material.emissive) {{
                    hoveredObj.material.emissive.setHex(0x000000);
                }}
                hoveredObj = null;
            }}
        }});

        // Controls button triggers
        document.getElementById('btn-top').addEventListener('click', () => {{
            // Rotate camera to look from top
            createjsTweenCamera(new THREE.Vector3(0, 150, 0.1), new THREE.Vector3(0,0,0));
        }});
        
        document.getElementById('btn-bottom').addEventListener('click', () => {{
            // Rotate camera to look from bottom
            createjsTweenCamera(new THREE.Vector3(0, -150, 0.1), new THREE.Vector3(0,0,0));
        }});
        
        document.getElementById('btn-reset').addEventListener('click', () => {{
            createjsTweenCamera(new THREE.Vector3(0, 120, 150), new THREE.Vector3(0,0,0));
        }});
        
        document.getElementById('btn-explode').addEventListener('click', () => {{
            targetExplode = targetExplode === 0.0 ? 1.0 : 0.0;
        }});
        
        // Custom simple animation interpolation for camera movement
        let camTargetPos = null;
        let camTargetLook = null;
        let camAnimProgress = 1.0;
        
        function createjsTweenCamera(targetPos, targetLook) {{
            camTargetPos = targetPos.clone();
            camTargetLook = targetLook.clone();
            camAnimProgress = 0.0;
        }}

        // Window resize
        window.addEventListener('resize', onWindowResize, false);
        function onWindowResize() {{
            camera.aspect = window.innerWidth / window.innerHeight;
            camera.updateProjectionMatrix();
            renderer.setSize(window.innerWidth, window.innerHeight);
        }}

        // Render loop
        function animate() {{
            requestAnimationFrame(animate);
            
            // Explode transition
            explodeFactor += (targetExplode - explodeFactor) * 0.1;
            updateExplodedView();
            
            // Camera interpolation
            if (camAnimProgress < 1.0) {{
                camAnimProgress += 0.05;
                camera.position.lerp(camTargetPos, 0.1);
                controls.target.lerp(camTargetLook, 0.1);
            }}
            
            controls.update();
            renderer.render(scene, camera);
        }}
        
        animate();
    </script>
</body>
</html>
"""
    
    # Save the file to workspace
    out_path = r"C:\Users\a1n4a\Desktop\pcb\pcb_3d_viewer.html"
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"3D HTML model viewer generated: {out_path}")
    return out_path

if __name__ == '__main__':
    generate_3d()
