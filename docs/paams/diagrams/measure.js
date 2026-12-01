// Include at end of <body>: draws wires if drawWires() exists, then writes canvas height for render.sh.
window.addEventListener('load',()=>{ if(window.drawWires) window.drawWires();
  const c=document.querySelector('.canvas')||document.body;
  document.body.setAttribute('data-h',Math.ceil(c.getBoundingClientRect().bottom)); });
