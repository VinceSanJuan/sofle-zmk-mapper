// File System Access fallback for browsers without it (Firefox).
// Chromium keeps its native API: this file does nothing when showOpenFilePicker exists.
// Instead of an OS file picker, "Import Keymaps" gets the repo keymaps from tools/serve.py,
// and Save writes straight back to them through the same server.
(function () {
  if (typeof window.showOpenFilePicker === 'function') return;

  const fileUrl = (path) => '/__fs/file?path=' + encodeURIComponent(path);

  class SofleFileHandle {
    constructor(path) {
      this.kind = 'file';
      this.name = path.split('/').pop();
      this.__sofleFsPath = path; // plain data, survives IndexedDB storage
    }
    async queryPermission() { return 'granted'; }
    async requestPermission() { return 'granted'; }
    async isSameEntry(other) { return !!other && other.__sofleFsPath === this.__sofleFsPath; }
    async getFile() {
      const res = await fetch(fileUrl(this.__sofleFsPath), { cache: 'no-store' });
      if (!res.ok) throw new Error('Read failed: ' + this.__sofleFsPath + ' (' + res.status + ')');
      return new File([await res.text()], this.name, { type: 'text/plain' });
    }
    async createWritable() {
      const path = this.__sofleFsPath;
      const parts = [];
      return {
        async write(data) { parts.push(data); },
        async close() {
          const res = await fetch(fileUrl(path), { method: 'PUT', body: new Blob(parts) });
          if (!res.ok) {
            console.error('Save failed:', path, res.status);
            alert('Save failed: ' + path + ' (' + res.status + '). Is the Keymap Editor task running?');
          }
        },
      };
    }
  }

  window.showOpenFilePicker = async function () {
    const res = await fetch('/__fs/keymaps', { cache: 'no-store' });
    if (!res.ok) throw new DOMException('Keymap list unavailable', 'AbortError');
    return (await res.json()).map((p) => new SofleFileHandle(p));
  };

  // The editor keeps handles in IndexedDB. Storage drops class methods, so give
  // stored handles their methods back when they are read.
  const revive = (value, depth = 0) => {
    if (!value || typeof value !== 'object' || depth > 3) return;
    if (typeof value.__sofleFsPath === 'string' && !(value instanceof SofleFileHandle)) {
      Object.setPrototypeOf(value, SofleFileHandle.prototype);
      return;
    }
    for (const v of Array.isArray(value) ? value : Object.values(value)) revive(v, depth + 1);
  };
  const origGet = IDBObjectStore.prototype.get;
  IDBObjectStore.prototype.get = function (...args) {
    const req = origGet.apply(this, args);
    req.addEventListener('success', () => revive(req.result));
    return req;
  };
})();
