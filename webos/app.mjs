import {mountBinaryStudio} from './binary-studio.mjs';

export function mount(host) {
  return mountBinaryStudio(host, {
    name:'Kritzel', extension:'.png', mime:'image/png', openExtensions:['.png'],
    protectOpenedFile:true, nativeURL:'./native/index.html?webos&gpu=0',
  });
}
