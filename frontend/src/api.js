// Reads one dashboard endpoint from the FastAPI backend (src/app.py, src/complaints.py).
export async function read(path, signal) {
  const response = await fetch(path, { signal })
  if (!response.ok) throw new Error('Could not load dashboard')
  return response.json()
}
