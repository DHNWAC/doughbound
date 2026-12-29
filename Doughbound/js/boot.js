'use strict';
(async () => {
  await Door.open();
  await store.open();
  startSound();
  fromHash();
  drawAlarm();
  addEventListener('pagehide', () => store.flush());
  document.addEventListener('visibilitychange', async () => { if (document.hidden) store.flush(); else if (await store.wake()) refresh(); });
  addEventListener('focus', async () => { if (!document.activeElement?.matches?.('input,textarea') && (await store.wake())) refresh(); });
  document.addEventListener('keydown', (e) => {
    if (e.key === '/' && !e.ctrlKey && !e.metaKey && !e.altKey && !dlg.open && !e.target.matches('input,textarea,select')) { e.preventDefault(); if (route.name !== 'collection') show('collection'); $('#q').focus(); }
  });
})();
