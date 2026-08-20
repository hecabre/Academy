/** Decodifica el payload de un JWT (sin verificar la firma — eso es
 * trabajo del backend) y revisa si `exp` ya pasó. Cualquier token
 * malformado se trata como expirado. */
export function isTokenExpired(token: string): boolean {
  try {
    const payload = token.split(".")[1];
    const decoded = JSON.parse(
      atob(payload.replace(/-/g, "+").replace(/_/g, "/")),
    );
    if (typeof decoded.exp !== "number") return true;
    return Date.now() >= decoded.exp * 1000;
  } catch {
    return true;
  }
}
