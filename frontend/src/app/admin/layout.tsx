"use client"
import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import { useAuthStore } from '../../../store/authStore'
import { useRouter } from 'next/navigation'
import { useSubmitForm } from '../../../hooks/useSubmitForm'
import { AuthUser } from '../../../interfaces/authStore.interface'
import { Loading } from '@/components/ui/loading'
import { AdminShell } from '@/components/admin/admin-shell'

// El store usa `persist` (localStorage): en el servidor y en el primer
// render del cliente todavía no lo leyó, así que `accessToken` aparece
// como null aunque sí haya sesión guardada. `useSyncExternalStore` es
// la forma correcta de suscribirse a ese momento (a diferencia de un
// `useState` + `useEffect`, no crashea en SSR ni genera un mismatch de
// hidratación de React, porque declara explícitamente el snapshot del
// servidor).
function useAuthHydrated() {
  return useSyncExternalStore(
    (callback) => useAuthStore.persist.onFinishHydration(callback),
    () => useAuthStore.persist.hasHydrated(),
    () => false,
  )
}

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const router = useRouter()
  const { setUSer } = useAuthStore()
  const hydrated = useAuthHydrated()
  const [checked, setChecked] = useState(false)
  const { submit } = useSubmitForm<Record<string, never>, AuthUser>({
    route: "/api/auth/me/",
    method: "GET",
    expectedStatus: 200,
    onSuccess: (user) => {
      setUSer(user)
      if (!user.is_staff) {
        router.replace("/")
        return
      }
      setChecked(true)
    },
  })
  const submitRef = useRef(submit)
  useEffect(() => {
    submitRef.current = submit
  }, [submit])

  useEffect(() => {
    if (!hydrated) return
    const { accessToken } = useAuthStore.getState()
    if (!accessToken) {
      router.replace("/auth/login")
      return
    }
    // No confiamos en el `isAuthenticated` persistido para dejar pasar:
    // se manda el token real al backend y es `/me/` quien valida si
    // sigue siendo válido (expirado/editado a mano en el storage, etc.).
    submitRef.current({})
  }, [hydrated, router])

  if (!hydrated || !checked) {
    return (
      <div className="flex flex-1 justify-around items-center py-16">
        <Loading label='Verificando acceso'/>
      </div>
    )
  }
  return <AdminShell>{children}</AdminShell>
}
