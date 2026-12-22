// Browser tests and evidence captures use their own ports and disposable database.
function isolatedPort(variable: string, fallback: number) {
  const value = Number(process.env[variable] ?? fallback)
  if (!Number.isInteger(value) || value < 1024 || value > 65535 || [4173, 5173, 8000, 8012].includes(value)) {
    throw new Error(`${variable} must be a valid, non-application port.`)
  }
  return value
}

export const frontendPort = isolatedPort('LINGUASEED_BROWSER_FRONTEND_PORT', 5193)
export const backendPort = isolatedPort('LINGUASEED_BROWSER_BACKEND_PORT', 8093)
if (frontendPort === backendPort) throw new Error('Browser-test ports must be distinct.')

export const isolatedFrontendOrigin = `http://127.0.0.1:${frontendPort}`
export const isolatedApiOrigin = `http://127.0.0.1:${backendPort}`
