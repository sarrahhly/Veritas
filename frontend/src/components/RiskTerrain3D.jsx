import React, { useState, useMemo, useEffect } from 'react'
import { Canvas } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import * as THREE from 'three'
import { ZONE_COLOR, ZONE_LABEL, ZONE_CLASS, ZONE_GLYPH, DQ_CLASS, DQ_LABEL } from '../constants'
import SceneCleanup from './SceneCleanup'
import SpriteLabel from './SpriteLabel'

// WebGL error boundary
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
          [!] 3D WebGL acceleration is unavailable on this environment. The equivalent audited ledger table is displayed below.
        </div>
      )
    }
    return this.props.children
  }
}

// 3D Axis Grid & Reference Threshold Planes (Auditor Paper Wire Palette)
function ReferencePlanes() {
  return (
    <group>
      {/* Base ground grid */}
      <gridHelper args={[24, 24, '#B8B09F', '#D6CFBD']} position={[0, -4, 0]} />

      {/* Altman distress cutoff plane (Z = 1.81) */}
      <mesh position={[-1.5, 0, 0]}>
        <planeGeometry args={[0.02, 10]} />
        <meshBasicMaterial color="#A3321F" transparent opacity={0.25} side={THREE.DoubleSide} />
      </mesh>

      {/* Beneish manipulation cutoff plane (M = -1.78) */}
      <mesh position={[0, 0, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <planeGeometry args={[14, 20]} />
        <meshBasicMaterial color="#B8862B" transparent opacity={0.15} side={THREE.DoubleSide} />
      </mesh>
    </group>
  )
}

// Wireframe ink trajectory line
function TrajectoryLine({ points }) {
  const lineObj = useMemo(() => {
    if (points.length < 2) return null
    const pts = points.map(p => new THREE.Vector3(p.x, p.y, p.z))
    const geometry = new THREE.BufferGeometry().setFromPoints(pts)
    const material = new THREE.LineBasicMaterial({ color: '#1C1B19', opacity: 0.8, transparent: true })
    return new THREE.Line(geometry, material)
  }, [points])

  useEffect(() => {
    return () => {
      if (lineObj) {
        lineObj.geometry?.dispose()
        lineObj.material?.dispose()
      }
    }
  }, [lineObj])

  if (!lineObj) return null

  return <primitive object={lineObj} />
}

// Individual Fiscal Year Node
function YearNode({ point, isSelected, onSelect }) {
  const [hovered, setHovered] = useState(false)
  const color = point.color || '#1C1B19'

  return (
    <group position={[point.x, point.y, point.z]}>
      {/* Node sphere */}
      <mesh
        onClick={(e) => { e.stopPropagation(); onSelect(point.raw) }}
        onPointerOver={(e) => { e.stopPropagation(); setHovered(true) }}
        onPointerOut={(e) => { e.stopPropagation(); setHovered(false) }}
      >
        <sphereGeometry args={[isSelected || hovered ? 0.42 : 0.28, 16, 16]} />
        <meshStandardMaterial
          color={color}
          roughness={0.5}
          metalness={0.1}
          emissive={isSelected || hovered ? color : '#000000'}
          emissiveIntensity={isSelected || hovered ? 0.3 : 0}
        />
      </mesh>

      {/* Label in 3D scene */}
      <SpriteLabel
        text={`FY${point.raw.fiscal_year}`}
        position={[0, 0.55, 0]}
        isSelected={isSelected}
      />
    </group>
  )
}

export default function RiskTerrain3D({ companyName, history = [] }) {
  const [selectedPoint, setSelectedPoint] = useState(null)
  const [viewMode, setViewMode] = useState('both') // 'both', '3d', 'table'

  const mappedPoints = useMemo(() => {
    if (!history || history.length === 0) return []
    const sorted = [...history].sort((a, b) => a.fiscal_year - b.fiscal_year)
    const n = sorted.length

    return sorted.map((h, i) => {
      const zScore = h.altman_score != null ? h.altman_score : 1.81
      const mScore = h.beneish_score != null ? h.beneish_score : -2.22

      const clampedZ = Math.max(-5, Math.min(15, zScore))
      const clampedM = Math.max(-6, Math.min(3, mScore))

      const x = (clampedZ - 1.81) * 0.8
      const y = (clampedM - (-1.78)) * 1.2
      const z = (i - n / 2) * 2.2

      const zone = h.altman_zone || h.beneish_zone || 'distress'
      const color = ZONE_COLOR[zone] || '#A3321F'

      return { x, y, z, color, raw: h }
    })
  }, [history])

  return (
    <div className="border border-[var(--ledger-rule-dark)] bg-[var(--paper-card)] p-5 space-y-4">
      {/* Header controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--ledger-rule)] pb-3">
        <div>
          <div className="text-[11px] font-mono uppercase tracking-widest text-[var(--ink-muted)]">
            3D Risk Surface & Trajectory
          </div>
          <h2 className="font-serif text-xl font-bold text-[var(--ink)] mt-0.5">
            {companyName} Multi-Year Vector Path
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
              camera={{ position: [9, 8, 14], fov: 45 }}
              style={{ width: '100%', height: '100%', background: '#FAF7F0' }}
            >
              <ambientLight intensity={1.2} />
              <pointLight position={[15, 20, 15]} intensity={1.5} />
              <ReferencePlanes />
              <TrajectoryLine points={mappedPoints} />
              {mappedPoints.map((p, idx) => (
                <YearNode
                  key={idx}
                  point={p}
                  isSelected={selectedPoint?.fiscal_year === p.raw.fiscal_year}
                  onSelect={setSelectedPoint}
                />
              ))}
              <OrbitControls makeDefault enableDamping dampingFactor={0.05} />
              <SceneCleanup />
            </Canvas>
          </WebGLErrorBoundary>

          {/* Legend Overlays */}
          <div className="absolute bottom-3 left-3 bg-[var(--paper-card)] border border-[var(--ledger-rule-dark)] px-3 py-2 text-[10px] font-mono text-[var(--ink)] space-y-1">
            <div className="font-bold border-b border-[var(--ledger-rule)] pb-0.5">Vector Axes Legend:</div>
            <div>X: Altman Z (Distress plane &lt; 1.81)</div>
            <div>Y: Beneish M (Manipulation plane &gt; -1.78)</div>
            <div>Z: Fiscal Timeline (Sequential)</div>
          </div>

          <div className="absolute top-3 right-3 bg-[var(--paper-card)] border border-[var(--ledger-rule-dark)] px-2.5 py-1 text-[11px] font-mono text-[var(--ink-muted)]">
            Left Click: Orbit • Right Click: Pan • Scroll: Zoom
          </div>
        </div>
      )}

      {/* Selected Point Inspector */}
      {selectedPoint && (
        <div className="p-3 bg-[var(--paper-subtle)] border-l-4 border-[var(--ink)] flex flex-wrap items-center justify-between gap-3 text-xs font-mono">
          <div className="flex items-center gap-3">
            <span className="font-bold text-sm text-[var(--ink)]">FY {selectedPoint.fiscal_year} Inspection</span>
            <span>Altman Z: <strong className="text-[var(--ink)]">{selectedPoint.altman_score?.toFixed(2) ?? '—'}</strong></span>
            <span>Beneish M: <strong className="text-[var(--ink)]">{selectedPoint.beneish_score?.toFixed(2) ?? '—'}</strong></span>
          </div>
          <button
            onClick={() => setSelectedPoint(null)}
            className="text-[11px] text-[var(--ink-muted)] hover:underline"
          >
            Clear Selection
          </button>
        </div>
      )}

      {/* Mandatory Dual Twin Table View */}
      {(viewMode === 'both' || viewMode === 'table') && (
        <div tabIndex={0} className="border border-[var(--ledger-rule)] overflow-x-auto">
          <table className="ledger-table">
            <thead>
              <tr>
                <th>Fiscal Period</th>
                <th style={{ textAlign: 'right' }}>Altman Z-Score</th>
                <th style={{ textAlign: 'center' }}>Z Classification</th>
                <th style={{ textAlign: 'right' }}>Beneish M-Score</th>
                <th style={{ textAlign: 'center' }}>M Classification</th>
                <th style={{ textAlign: 'center' }}>Data Quality</th>
              </tr>
            </thead>
            <tbody>
              {history.map((h, i) => (
                <tr
                  key={i}
                  onClick={() => setSelectedPoint(h)}
                  className={`cursor-pointer ${selectedPoint?.fiscal_year === h.fiscal_year ? 'bg-[#F2ECE1] font-bold' : ''}`}
                >
                  <td className="font-bold text-xs">FY {h.fiscal_year}</td>
                  <td style={{ textAlign: 'right' }} className="tabular-nums">
                    {h.altman_score != null ? h.altman_score.toFixed(2) : '—'}
                  </td>
                  <td style={{ textAlign: 'center' }}>
                    {h.altman_zone ? (
                      <span className={ZONE_CLASS[h.altman_zone] || 'stamp-chip stamp-neutral'}>
                        <span>{ZONE_GLYPH[h.altman_zone]}</span>
                        <span>{ZONE_LABEL[h.altman_zone]}</span>
                      </span>
                    ) : '—'}
                  </td>
                  <td style={{ textAlign: 'right' }} className="tabular-nums">
                    {h.beneish_score != null ? h.beneish_score.toFixed(2) : '—'}
                  </td>
                  <td style={{ textAlign: 'center' }}>
                    {h.beneish_zone ? (
                      <span className={ZONE_CLASS[h.beneish_zone] || 'stamp-chip stamp-neutral'}>
                        <span>{ZONE_GLYPH[h.beneish_zone]}</span>
                        <span>{ZONE_LABEL[h.beneish_zone]}</span>
                      </span>
                    ) : '—'}
                  </td>
                  <td style={{ textAlign: 'center' }}>
                    <span className={DQ_CLASS[h.data_quality] || 'stamp-chip stamp-neutral'}>
                      {DQ_LABEL[h.data_quality] || h.data_quality}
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
