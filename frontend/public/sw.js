// Only for alerts and "Install app". Nothing is kept offline.
self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const url = event.notification.data?.url
  if (url && /^https?:\/\//.test(url)) event.waitUntil(self.clients.openWindow(url))
})
