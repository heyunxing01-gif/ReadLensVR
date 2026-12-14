"""Self-contained alignment viewer. No server, web fonts or third-party scripts."""

import base64
import hashlib
import json


def render(data: dict) -> str:
    """Embed untrusted identifiers as JSON only. The viewer uses textContent for labels."""
    payload = json.dumps(data, ensure_ascii=True, separators=(",", ":"), allow_nan=False)
    # A script element is raw text even when its MIME type is application/json.
    payload = payload.replace("<", r"\u003c").replace(">", r"\u003e").replace("&", r"\u0026")
    digest = base64.b64encode(hashlib.sha256(_SCRIPT.encode("utf-8")).digest()).decode("ascii")
    return (_PAGE.replace("@SCRIPT_HASH@", digest).replace("@SCRIPT@", _SCRIPT)
            .replace("@DATA@", payload))


_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-@SCRIPT_HASH@'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>ReadLensVR · Read alignment</title>
<style>
:root{color-scheme:light;--ink:#163443;--muted:#516b78;--line:#d8e4e8;--teal:#006e69;--pale:#e8f5f3}
*{box-sizing:border-box}
body{margin:0;color:var(--ink);background:#f3f7f8;font:14px/1.55 system-ui,"Segoe UI",sans-serif;font-variant-numeric:tabular-nums}
main,header>div{width:min(97%,1730px);margin:auto;padding:0 12px}
header{background:#103c48;color:white}
header>div,.line,.tools,.switch,.legend,.pager,.brand,.inline{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
header>div,.line,.pager{justify-content:space-between}
header>div{padding-block:15px}
.brand{gap:9px}.brand b{font:700 21px Arial,sans-serif;letter-spacing:-.3px}
.brand span{border-left:1px solid #63858b;padding-left:12px;margin-left:4px;color:#deefef}
#loc{font:14px/1.4 Consolas,monospace;word-break:break-all;color:#dcf3f3}
.stats{display:grid;grid-template-columns:repeat(5,1fr);margin:18px 0;gap:1px;background:var(--line);border:1px solid var(--line);border-radius:12px;overflow:hidden}
.stat{background:#fff;padding:12px 19px}
.stat b{display:block;font:700 26px/1.35 Arial,sans-serif;letter-spacing:-.5px;color:#134751}
.stat span{color:var(--muted);font-size:13px}
.panel,details{border:1px solid var(--line);background:white;border-radius:12px;overflow:hidden}
.top{padding:16px 18px 12px}
h1{font-size:18px;line-height:1.35;margin:0}
#count{color:var(--teal);font-weight:600}
.tools{margin-top:14px;gap:12px 20px}
button,input{font:inherit;color:inherit;accent-color:var(--teal)}
button,label,summary{cursor:pointer}
button,#find{border:1px solid #c5d5dc;background:white;border-radius:6px;min-height:32px;padding:4px 11px}
button:hover:not(:disabled){background:#eff8fa}
button:disabled{opacity:.4;cursor:default}
button:focus-visible,input:focus-visible,summary:focus-visible,#scroll:focus-visible{outline:2px solid #00867f;outline-offset:1px}
.switch{display:inline-flex;gap:0;flex-wrap:nowrap}
.switch button{border-radius:0}
.switch button:first-child{border-radius:7px 0 0 7px}
.switch button:last-child{border-radius:0 7px 7px 0;border-left:0}
.switch button[aria-pressed="true"]{background:var(--teal);color:white;border-color:var(--teal)}
label{display:inline-flex;align-items:center;gap:5px;white-space:nowrap}
input[type=checkbox]{height:16px;width:16px;margin:0}
#find{width:185px;max-width:100%}
.legend,.muted,.help,.pager{font-size:13px;color:var(--muted)}
.legend{gap:5px 9px;margin-top:12px}
.key{display:inline-block;font:bold 14px/20px Consolas,monospace;text-align:center;color:#102836;width:21px;height:20px;border-radius:4px}
.A{background:#55cfb0}.C{background:#ffb052}.G{background:#74b7ff}.T{background:#f58ba6}
.legend span:last-child{margin-left:7px}
#inspect{padding:9px 18px;background:#edf7f6;border-block:1px solid #c9dfdf;font-size:13px;line-height:1.6;overflow-wrap:anywhere;min-height:41px;color:#124f50}
#scroll{max-height:62vh;min-height:85px;overflow:auto;position:relative;isolation:isolate}
table{border-spacing:0;table-layout:fixed;font-size:13px;text-align:center}
th,td{padding:0;white-space:nowrap}
thead{position:sticky;top:0;z-index:5;background:white}
thead th{height:25px;background:#f6f9fa;color:#496876;border-bottom:1px solid var(--line);font-weight:500}
thead tr.ref th{height:29px;background:#dcebee;color:#153948;border-bottom-color:#b4cbd0;font-weight:bold}
thead tr.depth th{background:#ebf5f6;height:29px;vertical-align:bottom}
thead tr.depth .left{vertical-align:middle}
.depth i{display:block;background:#288987;margin:auto;width:74%;min-width:3px;max-width:32px}
.left{position:sticky;left:0;text-align:left;padding:0 10px;z-index:3;box-shadow:inset -1px 0 var(--line);background:white}
tbody .left{height:34px;line-height:1.3;font-weight:500;border-bottom:1px solid #ebf0f2}
.id{display:flex;align-items:center;gap:7px}
.id .name{flex:1;overflow:hidden;text-overflow:ellipsis;font:13px Consolas,monospace}
.id small{white-space:nowrap;font-size:12px;color:#3f6471}
.left .heading{float:right;font-size:12px;font-weight:500;color:#43606b}
.id .dup{color:#8b4c05}
.id .n{width:23px;text-align:right;color:#094c55;font:600 13px Consolas,monospace}
tbody td,tr.ref th:not(.left){font:600 15px/1.05 Consolas,monospace}
td{height:34px;color:#4c626b;border-bottom:1px solid #ecf1f2}
tbody tr:nth-child(even){background:#f7fafb}
tbody tr:nth-child(even) .left{background:#f7fafb}
tbody tr:hover,tbody tr:hover .left{background:#e7f4f5}
.alt{color:#0f2230;border-left:1px solid white;border-right:1px solid white;font-weight:700}
.unknown{color:#66537b;background:#f2ebfa}.gap{color:#8599a2}
.tick{box-shadow:inset 1px 0 #d8e3e8}
td small{display:block;font:11px/1.35 Consolas,monospace;margin-top:2px}
.quality td{height:42px}
td:hover,thead th[data-p]:hover{outline:2px solid #135e68;outline-offset:-2px;cursor:crosshair}
#empty{padding:27px 19px;color:var(--muted);text-align:center}
.pager{padding:10px 17px;border-top:1px solid var(--line);gap:9px}
.inline{gap:9px}
details{margin:16px 0 24px;padding:13px 17px}
summary{font-weight:600}
.help{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px 24px;margin-top:10px}
.help p{margin:0}.help b{color:var(--ink)}
[hidden]{display:none!important}
@media(max-width:880px){.stats{grid-template-columns:repeat(3,1fr)}.stats div:last-child{grid-column:span 2}.stat{padding:8px 10px}.stat b{font-size:22px}.help{grid-template-columns:1fr}.tools{gap:10px}main,header>div{width:100%;padding-inline:9px}.top{padding-inline:12px}}
@media(max-width:610px){.id{flex-wrap:wrap;gap:2px 5px;padding-block:4px}.id .name{flex-basis:100%;font-size:12px}.id .n{margin-left:auto}.left{padding-inline:6px}.stat span{font-size:12px;overflow-wrap:anywhere}.stats{margin-block:10px}.brand span{font-size:13px}.legend span:last-child{margin-left:0}#inspect{padding-inline:11px}}
</style>
</head>
<body>
<header><div>
<div class="brand">
<svg width="32" height="30" viewBox="0 0 32 30" aria-hidden="true">
<path stroke="#81ded6" stroke-width="4" stroke-linecap="round" d="M3 5h19M10 15h19M3 25h19"/>
<path stroke="#ffc469" stroke-width="4" stroke-linecap="round" d="M15 15h4"/>
</svg>
<b>ReadLensVR</b><span>Read alignment</span>
</div>
<div id="loc"></div>
</div></header>
<noscript>Enable JavaScript in your browser to view this offline report.</noscript>
<main>
<section class="stats" id="stats" aria-label="Summary of all reads"></section>
<section class="panel" aria-label="Alignment matrix">
<div class="top">
<div class="line"><h1>Base-by-base alignment</h1><strong id="count" aria-live="polite"></strong></div>
<div class="tools">
<div class="switch" role="group" aria-label="Read coverage"><button id="full">Spanning reads</button><button id="all">All reads</button></div>
<label><input type="checkbox" id="diff">Mismatch columns only</label>
<label><input type="checkbox" id="nodup">Hide duplicates</label>
<label><input type="checkbox" id="showq">Show base quality</label>
<input type="search" id="find" aria-label="Search by read ID" placeholder="Search by read ID">
<button id="reset">Reset</button>
</div>
<div class="legend"><span>Mismatch</span><b class="key A">A</b><b class="key C">C</b><b class="key G">G</b><b class="key T">T</b>
<span>· Uncovered &nbsp; − Deletion &nbsp; N Unknown</span><span>Filters change the displayed reads. Summary counts and depth always use the full dataset.</span></div>
</div>
<div id="inspect"></div>
<div id="scroll" tabindex="0" aria-label="Scroll through the read alignment">
<table id="matrix" aria-label="Reads aligned to the reference"></table>
<div id="empty" role="status" hidden></div>
</div>
<div class="pager"><span id="caption"></span>
<div class="inline" id="pages"><button id="prev">Previous</button><span id="page"></span><button id="next">Next</button></div>
</div>
</section>
<details open><summary>How to read this report</summary>
<div class="help">
<p><b>Orientation.</b> “As read” preserves the original orientation. “Rev. comp.” shows the reverse complement with the quality scores in reverse order. Both orientations are expected.</p>
<p><b>Duplicates.</b> “Dup.” marks a read flagged as a possible duplicate in the input alignment. Unflagged reads may still come from the same original molecule.</p>
<p><b>Mismatches.</b> The count beside each read includes all A, C, G and T substitutions, even low-quality calls. “Mismatch columns only” shows positions with at least one substitution among the selected reads. “Indel” flags an insertion or deletion. Insertions have no reference column.</p>
<p><b>Quality and depth.</b> <span id="thresholds"></span> Teal bars show filtered fragment depth. Overlapping mates contribute at most one base per position. A colored mismatch alone cannot establish a variant.</p>
</div></details>
</main>
<script type="application/json" id="data">@DATA@</script>
<script>@SCRIPT@</script>
</body></html>"""

_SCRIPT = r""""use strict";
(() => {
const $ = id => document.getElementById(id);
const d = JSON.parse($("data").textContent);
const R = d.reference, sites = d.sites;
const rows = d.reads.slice().sort((a,b) => b.mismatches - a.mismatches);
const full = rows.filter(r => r.full);
const exact = full.filter(r => r.seq === R && !r.indel).length;
const maxDepth = sites.reduce((v,s) => Math.max(v,s.depth),0);
const minDepth = sites.reduce((v,s) => Math.min(v,s.depth),maxDepth);
const isAlt = (b,i) => b !== R[i] && /^[ACGT]$/.test(b) && /^[ACGT]$/.test(R[i]);
const dir = r => r.orientation === "same" ? "As read" : "Rev. comp.";
const q = v => v == null ? "—" : "Q" + v;
function el(tag,p,text,cls) {
    const n = document.createElement(tag);
    if (text != null) n.textContent = text;
    if (cls) n.className = cls;
    p.appendChild(n);
    return n;
}
$("loc").textContent = d.contig + "  " + d.start + "–" + d.end + " (" + d.strand + ")   ·   " + R.length + " nt";
$("thresholds").textContent = "Minimum scores are Q" + d.min_bq + " for base quality and MAPQ " + d.min_mapq + " for mapping quality.";
for (const [title,value] of [
    ["Overlapping reads",rows.length],["Spanning reads",full.length],
    ["Exact matches",exact],["Flagged duplicates",rows.filter(r => r.duplicate).length],
    ["Filtered fragment depth",minDepth === maxDepth ? maxDepth + "×" : minDepth + "–" + maxDepth + "×"]
]) {
    const stat=el("div",$("stats"),null,"stat");
    el("span",stat,title);
    el("b",stat,value);
}
const matrix=$("matrix"), scroll=$("scroll");
const narrow=matchMedia("(max-width:610px)");
let onlyFull=true, page=0, current=[], columns=[], perPage=0;
function select() {
    const id=$("find").value.trim().toLowerCase();
    current=(onlyFull ? full : rows).filter(r => !($("nodup").checked && r.duplicate)
            && r.id.toLowerCase().includes(id));
    columns=Array.from({length:R.length},(_,i)=>i);
    if ($("diff").checked) columns=columns.filter(i=>current.some(r=>isAlt(r.seq[i],i)));
    perPage=Math.max(1,Math.min(100,Math.floor(20000/Math.max(columns.length,1))));
    page=0;
    draw();
}
function draw() {
    $("full").setAttribute("aria-pressed",String(onlyFull));
    $("all").setAttribute("aria-pressed",String(!onlyFull));
    const offset=page*perPage, subset=current.slice(offset,offset+perPage);
    const nPages=Math.ceil(current.length/perPage);
    const size=columns.length;
    const tally=(n,one,more=one+"s")=>n+" "+(n===1?one:more);
    $("count").textContent=[tally(current.length,"read"),tally(size,"position"),
        tally(current.reduce((v,r)=>v+r.mismatches,0),"mismatch","mismatches")].join("  ·  ");
    $("pages").hidden=!size || nPages<=1;
    $("prev").disabled=page<=0;
    $("next").disabled=page+1>=nPages;
    $("page").textContent=(page+1)+" / "+nPages;
    $("caption").textContent="Positions start at 1 in the 5′ to 3′ direction. Reads with the most mismatches appear first.";
    $("inspect").textContent="Hover over or tap a base to see its coordinates, quality, depth and base counts. Scroll sideways for more positions.";
    matrix.replaceChildren();
    const reason=!rows.length ? "No reads overlap this interval." :
        onlyFull && !full.length ? "No read spans the full interval. Select All reads to see partial coverage." :
        !current.length ? "No reads match your filters." :
        !size ? "No substitutions in the selected reads. Clear Mismatch columns only to see all positions." : "";
    $("empty").textContent=reason;
    $("empty").hidden=!reason;
    matrix.hidden=!!reason;
    scroll.scrollLeft=0;
    scroll.scrollTop=0;
    if (reason) return;
    const labelWidth=narrow.matches?170:348;
    const detailed=$("diff").checked || size<=25;
    const width=Math.max(detailed?48:$("showq").checked?32:23,13+7*String(R.length).length*(detailed?1:0));
    matrix.style.width=Math.max(size*width+labelWidth,Math.min(scroll.clientWidth-16,size*90+labelWidth))+"px";
    matrix.className=$("showq").checked?"quality":"";
    const cg=el("colgroup",matrix);
    el("col",cg).style.width=labelWidth+"px";
    const head=el("thead",matrix);
    function header(cls,title) {
        const row=el("tr",head,null,cls);
        el("th",row,title,"left");
        return row;
    }
    const numbers=header("","Position");
    const bars=header("depth","Filtered depth");
    const bases=header("ref",narrow.matches?"Ref. 5′–3′":"Reference   5′ → 3′");
    el("span",bases.firstChild,narrow.matches?"Diff.":"Mismatches","heading");
    for (const i of columns) {
        const tick=i%10===0?"tick":"";
        const num=detailed || i===0 || (i+1)%5===0;
        const p=el("th",numbers,num?i+1:"",tick);
        const b=el("th",bars,null,tick);
        const ref=el("th",bases,R[i],tick);
        for (const cell of [p,b,ref]) cell.dataset.p=i;
        const depth=sites[i].depth;
        el("i",b).style.height=depth?Math.max(1,Math.round(depth*24/maxDepth))+"px":"0";
    }
    const body=el("tbody",matrix);
    subset.forEach((r,k)=>{
        const row=el("tr",body);
        row.dataset.index=offset+k;
        const th=el("th",row,null,"left");
        th.scope="row";
        th.title=[r.id,dir(r),r.duplicate?"Flagged duplicate":"No duplicate flag","MAPQ "+r.mapq,r.status].join(" · ");
        const group=el("div",th,null,"id");
        el("span",group,r.id,"name");
        el("small",group,dir(r));
        if (r.duplicate) el("small",group,"Dup.","dup");
        if (r.indel) el("small",group,"Indel");
        el("b",group,r.mismatches,"n").title="Raw mismatch count";
        for (const i of columns) {
            const base=r.seq[i];
            const cls=isAlt(base,i)?"alt "+base:base==="N"?"unknown":base==="."?"gap":i%10===0?"tick":"";
            const t=el("td",row,base==="."?"·":base==="-"?"−":base,cls);
            t.dataset.p=i;
            if ($("showq").checked && base!=="." && base!=="-") el("small",t,q(r.qual[i]));
        }
    });
}
function inspect(e) {
    const cell=e.target.closest("[data-p]");
    if (!cell) return;
    const i=Number(cell.dataset.p), s=sites[i];
    const g=d.strand==="-"?d.end-i:d.start+i;
    const r=current[cell.parentElement.dataset.index];
    const parts=["Position "+(i+1)+" (contig "+g+")","Reference "+R[i]];
    if (r) {
        const b=r.seq[i];
        const call=b==="."?"Uncovered":b==="-"?"Deletion":b+" "+q(r.qual[i]);
        parts.push(r.id+"  "+call,"MAPQ "+r.mapq,"Read status "+r.status.replaceAll("_"," ").replaceAll(";",", "));
    }
    parts.push("Raw depth "+s.raw_depth,"Filtered depth "+s.depth,"A "+s.A+" / C "+s.C+" / G "+s.G+" / T "+s.T);
    $("inspect").textContent=parts.join("  ·  ");
}
matrix.addEventListener("mouseover",inspect);
matrix.addEventListener("click",inspect);
$("full").onclick=()=>{onlyFull=true;select()};
$("all").onclick=()=>{onlyFull=false;select()};
$("prev").onclick=()=>{if(page>0){page--;draw()}};
$("next").onclick=()=>{if((page+1)*perPage<current.length){page++;draw()}};
$("find").oninput=select;
for (const id of ["diff","nodup","showq"]) $(id).onchange=select;
$("reset").onclick=()=>{
    onlyFull=true;
    for (const id of ["diff","nodup","showq"]) $(id).checked=false;
    $("find").value="";
    select();
};
narrow.addEventListener("change",draw);
select();
})();
"""
