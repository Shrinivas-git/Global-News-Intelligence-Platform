// Alerts shown by the phone or computer, while the site is open.
export const canNotify = 'Notification' in window && 'serviceWorker' in navigator

export async function notify(title: string, body: string, url: string) {
  if (!canNotify || Notification.permission !== 'granted') return
  const registration = await navigator.serviceWorker.ready
  await registration.showNotification(title, {
    body,
    icon: '/icon-192.png',
    tag: url,
    data: { url },
  })
}
