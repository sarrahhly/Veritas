import React, { useState, useMemo } from 'react'
import { Canvas } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import { Link } from 'react-router-dom'
import { ZONE_COLOR, ZONE_LABEL, ZONE_CLASS, ZONE_GLYPH, DQ_CLASS, DQ_LABEL } from '../constants'
import SceneCleanup from './SceneCleanup'
import SpriteLabel from './SpriteLabel'

class WebGLErrorBoundary extends React.Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false }
  }
  static getDerivedStateFromError() {
    return { hasError: true }
  }
  render() {
    if (this.state.hasError) {
      return (
        <div className="p-8 text-center text-xs font-mono text-[var(--oxblood)] bg-[var(--paper-subtle)] border border-[var(--oxblood)]">
          [!] 3D WebGL acceleration is unavailable on this device. See equivalent peer data table below.
        </div>
      )
    }
    return this.props.children
  }
}

function PeerPlanes() {
  return (
    <group>
      {/* Base ground grid */}
      <gridHelper args={[24, 24, '#B8B09F', '#D6CFBD']} position={[0, -4, 0]} />

      {/* Altman distress vertical boundary plane (Z = 1.81) */}
      <mesh position={[-1.0, 0, 0]} rotation={[0, 0, 0]}>
        <planeGeometry args={[0.02, 10]} />
        <meshBasicMaterial color="#A3321F" transparent opacity={0.25} side={THREE.DoubleSide} />
      </mesh>

      {/* Beneish manipulation horizontal boundary plane (M = -1.78) */}
      <mesh position={[0, 0, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <planeGeometry args={[14, 16]} />
        <meshBasicMaterial color="#B8862B" transparent opacity={0.15} side={THREE.DoubleSide} />
      </mesh>
    </group>
  )
}

function CompanyPeerNode({ node, isSelected, onSelect }) {
  const [hovered, setHovered] = useState(false)
  const color = node.color || '#A3321F'

  return (
    <group position={[node.x, node.y, node.z]}>
      {/* Cylinder pedestal */}
      <mesh
        onClick={(e) => { e.stopPropagation(); onSelect(node.raw) }}
        onPointerOver={(e) => { e.stopPropagation(); setHovered(true) }}
        onPointerOut={(e) => { e.stopPropagation(); setHovered(false) }}
      >
        <cylinderGeometry args={[isSelected || hovered ? 0.42 : 0.32, isSelected || hovered ? 0.42 : 0.32, 0.35, 16]} />
        <meshStandardMaterial
          color={color}
          roughness={0.5}
          metalness={0.1}
          emissive={isSelected || hovered ? color : '#000000'}
          emissiveIntensity={isSelected || hovered ? 0.4 : 0}
        />
      </mesh>

      {/* Label in 3D scene */}
      <SpriteLabel
        text={node.raw.company.name}
        position={[0, 0.55, 0]}
        isSelected={isSelected}
      />
    </group>
  )
}

export default function PeerSpace3D({ sectorName, fiscalYear, peerRows = [] }) {
  const [selectedPeer, setSelectedPeer] = useState(null)
  const [viewMode, setViewMode] = useState('both') // 'both', '3d', 'table'

  const mappedNodes = useMemo(() => {
    if (!peerRows || peerRows.length === 0) return []
    const n = peerRows.length

    return peerRows.map((row, i) => {
      const zScore = row.altman?.score != null ? row.altman.score : 1.81
      const mScore = row.beneish?.score != null ? row.beneish.score : -2.22
      const pct = row.altman?.sector_percentile ?? 50

      const clampedZ = Math.max(-5, Math.min(15, zScore))
      const clampedM = Math.max(-6, Math.min(3, mScore))

      const x = (clampedZ - 1.81) * 0.8
      const y = (clampedM - (-1.78)) * 1.2
      const z = (pct / 100 - 0.5) * 8.0

      const zone = row.altman?.zone || row.beneish?.zone || 'distress'
      const color = ZONE_COLOR[zone] || '#A3321F'

      return { x, y, z, color, raw: row }
    })
  }, [peerRows])

  return (
    <div className="border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] p-5 space-y-4">
      {/* Header controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--ledger-rule)] pb-3">
        <div>
          <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--ink-muted)]">
            3D Sector Distribution Surface
          </div>
          <h2 className="font-serif text-xl font-bold text-[var(--ink)] mt-0.5">
            {sectorName.toUpperCase()} — FY {fiscalYear} Cross-Sectional Geometry
          </h2>
        </div>

        {/* View toggles */}
        <div className="inline-flex border border-[var(--ledger-rule-dark)] bg-[var(--paper-subtle)] text-xs font-mono">
          <button
            onClick={() => setViewMode('both')}
            className={`px-3 py-1 transition-colors ${
              viewMode === 'both' ? 'bg-[var(--ink)] text-[var(--paper)] font-bold' : 'text-[var(--ink-muted)] hover:text-[var(--ink)]'
            }`}
          >
            Scene & Ledger
          </button>
          <button
            onClick={() => setViewMode('3d')}
            className={`px-3 py-1 transition-colors border-l border-[var(--ledger-rule-dark)] ${
              viewMode === '3d' ? 'bg-[var(--ink)] text-[var(--paper)] font-bold' : 'text-[var(--ink-muted)] hover:text-[var(--ink)]'
            }`}
          >
            3D Only
          </button>
          <button
            onClick={() => setViewMode('table')}
            className={`px-3 py-1 transition-colors border-l border-[var(--ledger-rule-dark)] ${
              viewMode === 'table' ? 'bg-[var(--ink)] text-[var(--paper)] font-bold' : 'text-[var(--ink-muted)] hover:text-[var(--ink)]'
            }`}
          >
            Ledger Twin
          </button>
        </div>
      </div>

      {/* 3D WebGL Canvas Viewport */}
      {(viewMode === 'both' || viewMode === '3d') && (
        <div className="relative w-full h-80 sm:h-96 border border-[var(--ledger-rule)] bg-[#FAF7F0] overflow-hidden">
          <WebGLErrorBoundary>
            <Canvas
              camera={{ position: [8, 8, 12], fov: 45 }}
              style={{ width: '100%', height: '100%', background: '#FAF7F0' }}
            >
              <ambientLight intensity={1.2} />
              <pointLight position={[15, 20, 15]} intensity={1.5} />
              <PeerPlanes />
              {mappedNodes.map((node, idx) => (
                <CompanyPeerNode
                  key={idx}
                  node={node}
                  isSelected={selectedPeer?.company?.id === node.raw.company.id}
                  onSelect={setSelectedPeer}
                />
              ))}
              <OrbitControls makeDefault enableDamping dampingFactor={0.05} />
              <SceneCleanup />
            </Canvas>
          </WebGLErrorBoundary>

          {/* Coordinate overlays */}
          <div className="absolute bottom-3 left-3 bg-[var(--paper-card)] border border-[var(--ledger-rule-dark)] px-3 py-2 text-[10px] font-mono text-[var(--ink)] space-y-1">
            <div className="font-bold border-b border-[var(--ledger-rule)] pb-0.5">Axes Mapping:</div>
            <div>X: Altman Z (Distress boundary &lt; 1.81)</div>
            <div>Y: Beneish M (Manipulation boundary &gt; -1.78)</div>
            <div>Z: Sector Percentile Spread</div>
          </div>

          <div className="absolute top-3 right-3 bg-[var(--paper-card)] border border-[var(--ledger-rule-dark)] px-2.5 py-1 text-[11px] font-mono text-[var(--ink-muted)]">
            Left Click: Orbit • Right Click: Pan • Scroll: Zoom
          </div>
        </div>
      )}

      {/* Selected Inspector */}
      {selectedPeer && (
        <div className="p-3 bg-[var(--paper-subtle)] border-l-4 border-[var(--ink)] flex flex-wrap items-center justify-between gap-3 text-xs font-mono">
          <div className="flex items-center gap-3">
            <span className="font-bold text-sm text-[var(--ink)]">{selectedPeer.company.name}</span>
            <span>Altman Z: <strong className="text-[var(--ink)]">{selectedPeer.altman?.score?.toFixed(2) ?? '—'}</strong></span>
            <span>Beneish M: <strong className="text-[var(--ink)]">{selectedPeer.beneish?.score?.toFixed(2) ?? '—'}</strong></span>
            <span>Sector Percentile: <strong className="text-[var(--ink)]">{selectedPeer.altman?.sector_percentile?.toFixed(0) ?? '—'}th</strong></span>
          </div>
          <Link
            to={`/company/${selectedPeer.company.id}`}
            className="text-[11px] text-[var(--ink)] font-bold underline"
          >
            Open Dossier →
          </Link>
        </div>
      )}

      {/* Equivalent Peer Table */}
      {(viewMode === 'both' || viewMode === 'table') && (
        <div tabIndex={0} className="border border-[var(--ledger-rule)] overflow-x-auto">
          <table className="ledger-table">
            <thead>
              <tr>
                <th>Entity Name</th>
                <th style={{ textAlign: 'right' }}>Altman Z-Score</th>
                <th style={{ textAlign: 'center' }}>Z Percentile</th>
                <th style={{ textAlign: 'right' }}>Beneish M-Score</th>
                <th style={{ textAlign: 'center' }}>M Percentile</th>
                <th style={{ textAlign: 'center' }}>Data Quality</th>
              </tr>
            </thead>
            <tbody>
              {peerRows.map((r, i) => (
                <tr
                  key={i}
                  onClick={() => setSelectedPeer(r)}
                  className={`cursor-pointer ${selectedPeer?.company?.id === r.company.id ? 'bg-[#F2ECE1] font-bold' : ''}`}
                >
                  <td>
                    <Link to={`/company/${r.company.id}`} className="hover:underline font-bold text-xs">
                      {r.company.name}
                    </Link>
                  </td>
                  <td style={{ textAlign: 'right' }} className="tabular-nums">
                    {r.altman?.score != null ? r.altman.score.toFixed(2) : '—'}
                  </td>
                  <td style={{ textAlign: 'center' }} className="tabular-nums">
                    {r.altman?.sector_percentile != null ? `${r.altman.sector_percentile.toFixed(0)}th` : '—'}
                  </td>
                  <td style={{ textAlign: 'right' }} className="tabular-nums">
                    {r.beneish?.score != null ? r.beneish.score.toFixed(2) : '—'}
                  </td>
                  <td style={{ textAlign: 'center' }} className="tabular-nums">
                    {r.beneish?.sector_percentile != null ? `${r.beneish.sector_percentile.toFixed(0)}th` : '—'}
                  </td>
                  <td style={{ textAlign: 'center' }}>
                    <span className={DQ_CLASS[r.altman?.data_quality || r.beneish?.data_quality || 'not_computable'] || 'stamp-chip stamp-neutral'}>
                      {DQ_LABEL[r.altman?.data_quality || r.beneish?.data_quality || 'not_computable']}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
