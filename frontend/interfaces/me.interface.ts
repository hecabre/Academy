/** Respuesta de GET /api/auth/me/ — perfil del usuario autenticado.
 * El backend usa el mismo serializer (UserSerializer) para el `user`
 * de la respuesta de login. */
export interface MeResponse {
  id: number
  email: string
  first_name: string
  last_name: string
  phone: string
  is_verified: boolean
  is_staff: boolean
  date_joined: string
  timezone: string | Date
}
