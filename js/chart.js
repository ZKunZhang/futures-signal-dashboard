const format = (value, digits = 2) => value == null || !Number.isFinite(value) ? '—' : value.toFixed(digits);

export class DashboardChart {
  constructor(canvas, noDataText) {
    this.canvas = canvas; this.context = canvas.getContext('2d'); this.noDataText = noDataText;
    this.rows = []; this.visible = 110; this.offset = 0; this.dragX = null; this.hoverX = null;
    canvas.addEventListener('wheel', event => { event.preventDefault(); this.visible = Math.max(25, Math.min(this.rows.length, this.visible + (event.deltaY > 0 ? 15 : -15))); this.draw(); }, {passive:false});
    canvas.addEventListener('mousedown', event => this.dragX = event.clientX);
    addEventListener('mouseup', () => this.dragX = null);
    canvas.addEventListener('mousemove', event => this.onMove(event));
    canvas.addEventListener('mouseleave', () => { this.hoverX = null; this.draw(); });
    addEventListener('resize', () => this.draw());
  }

  setRows(rows) { this.rows = rows; this.offset = 0; this.draw(); }
  setNoDataText(text) { this.noDataText = text; this.draw(); }
  onMove(event) {
    this.hoverX = event.offsetX;
    if (this.dragX != null) {
      const step = this.canvas.clientWidth / this.visible, delta = Math.round((event.clientX - this.dragX) / step);
      if (delta) { this.offset = Math.max(0, Math.min(this.rows.length - this.visible, this.offset + delta)); this.dragX = event.clientX; }
    }
    this.draw();
  }

  draw() {
    const ctx = this.context, dpr = devicePixelRatio || 1, rect = this.canvas.getBoundingClientRect();
    this.canvas.width = rect.width * dpr; this.canvas.height = rect.height * dpr; ctx.setTransform(dpr,0,0,dpr,0,0);
    const W = rect.width, H = rect.height, pad = {l:58,r:16,t:16,b:116}, count = Math.min(this.visible, this.rows.length);
    const end = Math.max(count, this.rows.length - this.offset), start = Math.max(0, end - count), data = this.rows.slice(start, end);
    ctx.clearRect(0,0,W,H);
    if (!data.length) { ctx.fillStyle = getComputedStyle(document.body).getPropertyValue('--muted'); ctx.font = '14px system-ui'; ctx.textAlign = 'center'; ctx.fillText(this.noDataText,W/2,H/2); return; }
    const low = Math.min(...data.map(row => row.low)), high = Math.max(...data.map(row => row.high)), range = high - low || 1;
    const y = value => pad.t + (high - value) / range * (H - pad.t - pad.b), step = (W - pad.l - pad.r) / data.length, x = i => pad.l + (i + .5) * step;
    ctx.strokeStyle = '#24344d'; ctx.fillStyle = '#8fa1ba'; ctx.font = '11px system-ui'; ctx.textAlign = 'right';
    for (let j=0;j<=5;j++) { const yy=pad.t+j*(H-pad.t-pad.b)/5,value=high-j*range/5; ctx.beginPath();ctx.moveTo(pad.l,yy);ctx.lineTo(W-pad.r,yy);ctx.stroke();ctx.fillText(format(value),pad.l-7,yy+4); }
    data.forEach((row,i) => { const xx=x(i),color=row.close>=row.open?'#20c997':'#ff6577';ctx.strokeStyle=color;ctx.fillStyle=color;ctx.beginPath();ctx.moveTo(xx,y(row.high));ctx.lineTo(xx,y(row.low));ctx.stroke();const yy=Math.min(y(row.open),y(row.close)),height=Math.max(1,Math.abs(y(row.open)-y(row.close)));ctx.fillRect(xx-Math.max(1,step*.28),yy,Math.max(2,step*.56),height);if(row.signal==='LONG'||row.signal==='SHORT'){ctx.font='10px system-ui';ctx.textAlign='center';ctx.fillText(row.signal==='LONG'?'▲':'▼',xx,row.signal==='LONG'?y(row.low)+14:y(row.high)-7);}});
    const line = (key,color) => { ctx.strokeStyle=color;ctx.lineWidth=1.5;ctx.beginPath();let pen=false;data.forEach((row,i)=>{if(row[key]==null)return;pen?ctx.lineTo(x(i),y(row[key])):ctx.moveTo(x(i),y(row[key]));pen=true;});ctx.stroke(); };
    line('ef','#f7c948'); line('es','#59a7ff');
    const rsiTop=H-88,rsiBottom=H-24;ctx.strokeStyle='#24344d';ctx.fillStyle='#8fa1ba';ctx.textAlign='right';[30,50,70].forEach(value=>{const yy=rsiBottom-value/100*(rsiBottom-rsiTop);ctx.beginPath();ctx.moveTo(pad.l,yy);ctx.lineTo(W-pad.r,yy);ctx.stroke();ctx.fillText(value,pad.l-7,yy+4);});
    ctx.strokeStyle='#b48cff';ctx.beginPath();let pen=false;data.forEach((row,i)=>{if(row.rsi==null)return;const yy=rsiBottom-row.rsi/100*(rsiBottom-rsiTop);pen?ctx.lineTo(x(i),yy):ctx.moveTo(x(i),yy);pen=true;});ctx.stroke();
    if (this.hoverX != null) { const i=Math.max(0,Math.min(data.length-1,Math.floor((this.hoverX-pad.l)/step))),row=data[i],xx=x(i);ctx.strokeStyle='#ffffff55';ctx.beginPath();ctx.moveTo(xx,pad.t);ctx.lineTo(xx,rsiBottom);ctx.stroke();const text=`${row.timestamp}  O ${format(row.open)} H ${format(row.high)} L ${format(row.low)} C ${format(row.close)}  RSI ${format(row.rsi)}`;ctx.font='12px system-ui';ctx.textAlign='left';const width=ctx.measureText(text).width+14,boxX=Math.min(W-width-8,Math.max(pad.l,xx-width/2));ctx.fillStyle='#07101eee';ctx.fillRect(boxX,pad.t+5,width,25);ctx.fillStyle='#e8eef8';ctx.fillText(text,boxX+7,pad.t+22); }
  }
}

export { format };
