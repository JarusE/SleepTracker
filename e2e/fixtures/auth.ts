export const E2E_EMAIL = process.env.E2E_EMAIL || 'e2e@test.example.com'
export const E2E_PASSWORD = process.env.E2E_PASSWORD || 'TestPassword123!'
export const API_BASE_URL = process.env.E2E_API_URL || 'http://127.0.0.1:8001'

export async function registerE2EUser(
  request: { post: (url: string, options: { data: { email: string; password: string } }) => Promise<{ status: () => number }> }
) {
  const response = await request.post(`${API_BASE_URL}/auth/register`, {
    data: { email: E2E_EMAIL, password: E2E_PASSWORD },
  })
  const status = response.status()
  if (status !== 201 && status !== 400) {
    throw new Error(`E2E user registration failed with status ${status}`)
  }
}
