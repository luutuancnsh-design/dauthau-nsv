/* Gắn nhãn sản phẩm Roche từ tên gói, tên lô và danh mục hàng. Dùng chung cho web và task cập nhật. */
(function(g){
const R=(s)=>new RegExp(s,'i');
const CB='cobas[\\s®-]*';
const LIST=[
 ['cobas e (miễn dịch)',R(CB+'e[\\s-]*(411|601|602|801|402)(?!\\d)')],
 ['cobas c (sinh hóa)',R(CB+'c[\\s-]*(111|311|501|502|503|701|702|703)(?!\\d)')],
 ['cobas pro',R(CB+'pro(?![a-z])')],['cobas pure',R(CB+'pure(?![a-z])')],
 ['cobas integra',R(CB+'integra')],
 ['cobas b (khí máu)',R(CB+'b[\\s-]*(101|121|123|221)(?!\\d)')],
 ['cobas u (nước tiểu)',R(CB+'u[\\s-]*(411|601|701)(?!\\d)')],
 ['cobas t (đông máu)',R(CB+'t[\\s-]*(411|511|711)(?!\\d)')],
 ['cobas m (huyết học)',R(CB+'m[\\s-]*511')],['cobas 6500 (nước tiểu)',R(CB+'6500')],
 ['cobas 6000',R(CB+'6000')],
 ['cobas 8000',R(CB+'8000|'+CB+'8100')],['cobas infinity',R(CB+'infinity')],
 ['cobas SHPT',R(CB+'(4800|5800|6800|8800|ampliprep|taqman|x[\\s-]*480|z[\\s-]*480|p[\\s-]*480)')],
 ['cobas Liat',R(CB+'liat|(?<![a-z])liat(?![a-z])')],['cobas h 232',R(CB+'h[\\s-]*232')],
 ['Elecsys',R('elecsys')],['Tina-quant',R('tina[\\s-]*quant')],
 ['Ventana',R('ventana')],['BenchMark',R('bench[\\s-]*mark[\\s-]*(ultra|xt|gx|special|lt)?')],
 ['LightCycler',R('light[\\s-]*cycler')],['MagNA Pure',R('magna[\\s-]*pure')],['AVENIO',R('avenio')],
 ['CoaguChek',R('coagu[\\s-]*chek')],['Accu-Chek',R('accu[\\s-]*chek')],
 ['Combur',R('(?<![a-z])combur')],
 ['ECLIA (điện hóa phát quang)',R('(?<![a-z])eclia(?![a-z])|điện\\s*(hóa|hoá)\\s*phát\\s*quang|electro[\\s-]*chemiluminescen')],
 ['Herceptin',R('(?<![a-z])herceptin')],['Avastin',R('(?<![a-z])avastin')],['MabThera',R('(?<![a-z])mab[\\s-]*thera')],['Tecentriq',R('(?<![a-z])tecentriq')],
 ['Perjeta',R('(?<![a-z])perjeta')],['Kadcyla',R('(?<![a-z])kadcyla')],['Phesgo',R('(?<![a-z])phesgo')],['Gazyva',R('(?<![a-z])gazyva')],['Alecensa',R('(?<![a-z])alecensa')],
 ['Roche',R('(?<![a-z])roche(?![a-z])')],['cobas',R('(?<![a-z])cobas(?![a-z])')]
];
const ORDER=['Roche','cobas','cobas e (miễn dịch)','cobas c (sinh hóa)','cobas pro','cobas pure','cobas integra','cobas b (khí máu)','cobas u (nước tiểu)','cobas t (đông máu)','cobas m (huyết học)','cobas 6500 (nước tiểu)','cobas 6000','cobas 8000','cobas infinity','cobas SHPT','cobas Liat','cobas h 232','Elecsys','Tina-quant','Ventana','BenchMark','LightCycler','MagNA Pure','AVENIO','CoaguChek','Accu-Chek','Combur','ECLIA (điện hóa phát quang)','Herceptin','Avastin','MabThera','Tecentriq','Perjeta','Kadcyla','Phesgo','Gazyva','Alecensa'];
function nhan(text){
 const t=String(text||'');if(!t)return[];const s=new Set();
 for(const [k,re] of LIST)if(re.test(t))s.add(k);
 /* BenchMark chỉ tính khi cùng ngữ cảnh Ventana/nhuộm/hóa mô */
 if(s.has('BenchMark')&&!s.has('Ventana')&&!/nhuộm|hóa mô|hoá mô|ihc|ish/i.test(t))s.delete('BenchMark');
 /* Có sản phẩm Roche thì thêm nhãn hãng Roche */
 if(s.size&&!s.has('Roche'))s.add('Roche');
 if([...s].some((k)=>/^cobas /.test(k)))s.delete('cobas');
 return sort([...s]);
}
function sort(a){return a.slice().sort((x,y)=>{const i=ORDER.indexOf(x),j=ORDER.indexOf(y);return (i<0?99:i)-(j<0?99:j)||x.localeCompare(y)})}
g.NHAN={nhan,sort,ORDER,LIST};
})(typeof globalThis!=='undefined'?globalThis:this);
if(typeof module!=='undefined')module.exports=globalThis.NHAN;
