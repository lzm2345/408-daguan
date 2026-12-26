#import "@preview/ezexam:0.3.1" as ezexam
#import "@preview/cetz:0.5.2" as cetz
#import "@preview/fletcher:0.5.8" as fletcher: diagram, node, edge
#let exam-diagram = diagram.with(node-stroke: 0.065em, node-fill: white, edge-stroke: 0.065em)
#let emphasis = underline.with(stroke: (thickness: 0.08em, dash: (array: (0pt, 1em), phase: 0.5em), cap: "round"), offset: 0.19em)
#let gap = 0.60em
#let inline-node(columns: auto, ..fields) = {
 let cells = fields.pos()
 box(baseline: 26%)[
  #set par(leading: 0pt, spacing: 0pt, justify: false)
  #table(columns: if columns == auto { cells.len() } else { columns },
    inset: (x: 0.4em, y: 0.1em), align: center + horizon, stroke: 0.5pt, ..cells)
 ]
}
#let choices(..args)=block(above:0.83em,below:0pt,ezexam.choices(r-gap: 0.60em,c-gap: 9pt,spacing:4pt,..args))
#let statements(columns:1,..args) = block(above:0.60em,below:0pt,
 grid(columns: if type(columns)==int { (1fr,)*columns } else {columns},row-gutter: gap, ..args.named(),..args.pos()))
#let subquestions(start:1,allow-oversize:false,after-heading:false,body)={
 set enum(numbering:"（1）",start:start,indent:0pt,body-indent:0.2em,spacing:0.69em)
 v(gap,weak:true)
 body
}
#let fit-width(it) = layout(size => {
 let amount=measure(it.body).width
 if amount>size.width {scale(size.width/amount*100%,reflow:true,it)} else {it}
})
#let card-style(body)={
 set page(width: 740pt,height:auto, margin:(x:130pt,y:14pt),header:none,footer:none,fill:none)
 set text(font: ("Times New Roman","SimSun","Microsoft YaHei","Segoe UI Symbol"), size:12pt,lang:"zh",top-edge:"bounds",bottom-edge:"bounds", fill:rgb("#151515"))
 set par(justify:true,leading:0.66em,spacing:0.79em)
 set table(stroke:0.56pt,inset:(x:4.0pt,y:4.4pt),align:left+horizon)
 show math.equation: set text(font:("New Computer Modern Math","Cambria Math","SimSun"))
 show math.equation: it => math.display(it)
 show math.equation.where(block:false): it => h(.14em,weak:true)+it+h(.14em,weak:true)
 show math.equation.where(block:true): set block(above:gap,below:gap)
 set math.cases(gap:0.45em)
 set math.mat(align:center,row-gap:0.45em)
 show figure: it => {
  set block(above:0.75em,below:0.65em)
  show align: jt => jt
  fit-width(it)
 }
 set figure(numbering:none)
 show figure.caption: set text(size:.93em)
 show align: it => {
  if it.alignment==center {v(gap,weak:true);fit-width(it)} else {it}
 }
 set raw(theme:none)
 show raw: set text(font: ("Consolas","SimSun","Segoe UI Symbol"),size:1.10em)
 show raw.where(block:true): set par(leading:0.52em,spacing:0pt,justify:false)
 show raw.where(block:true):set block(above:0.55em,below:0.55em)
 show table: set par(leading: .38em, spacing:.2em,justify:false)
 show strong: set text(font:("Microsoft YaHei","Segoe UI Symbol"),weight:"bold",size:0.96em)
 body
}
#let card(body)=block(width:100%,body)
#let solution(body) = {
 set text(size:11.7pt)
 body
}
#let note(body) = block(inset:(left:8pt,y:1pt),stroke:(left:2.0pt+rgb("#23afa9")),width:100%)[
  #set text(font:("Microsoft YaHei","Segoe UI Symbol","Cambria Math","SimSun"),fill:rgb("#087976"),size:10.9pt)
  #set par(justify:false,leading:.61em)
  #body
]
#let answer-key-letter(letter)=text(font:"Microsoft YaHei",size:12pt,weight:"bold",fill:rgb("#dd4b1e"))[答案　#letter]
