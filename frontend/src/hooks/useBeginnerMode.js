import { useState, useEffect } from 'react'

const KEY = 'veritas_beginner_mode'

export function useBeginnerMode() {
  const [beginner, setBeginner] = useState(() => {
    const stored = localStorage.getItem(KEY)
    return stored === null ? true : stored === 'true'
  })

  const toggle = () => setBeginner(b => {
    localStorage.setItem(KEY, String(!b))
    return !b
  })

  return { beginner, toggle }
}
