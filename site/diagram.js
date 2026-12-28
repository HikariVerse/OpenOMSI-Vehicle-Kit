// Axonometric explanatory drawing. Side scale 50 units per m, only the marked
// longitudinal positions are measurements. No vehicle meshes or image dependencies.
function bodyFigure(){
 const series=(n,f)=>Array.from({length:n},(_,i)=>f(i)).join('');
 const tyre=(x,back)=>`<g transform="translate(${x} 128)" stroke-width="1.5">
 <ellipse cx="6" cy="-2.7" rx="26.3" ry="26" fill="#172f3d"/>
 <circle r="26.5" fill="#263d4d"/><circle r="23.9" fill="none" stroke="#607380" stroke-width=".9"/>
 <circle r="16.1" fill="#d9e6de"/><circle r="14" fill="#789595"/><circle r="12" fill="#c4d8d2" stroke="#789595"/>
 ${series(10,i=>`<circle r="1.56" cx="10.5" fill="#395256" stroke="none" transform="rotate(${i*36})"/>`)}
 <circle r="${back?'8':'7'}" fill="#466570"/><circle r="4.8" fill="#a4bcb5"/>
 </g>`;
 const slide=x=>`<g transform="translate(${x} 12)">
 <rect width="61" height="125" x="-1.5" y="1" rx="2" fill="#152f3a"/>
 ${series(2,i=>`<g transform="translate(${31*i} 3)"><rect width="27" height="119" rx="1.8" fill="url(#pane)"/>
 <path d="M3 106V8M20 41V92l-16 3M20 54L4 49" stroke="#efc269" stroke-width="1.5" fill="none"/>
 <path d="M2 33H25 M2 102H25" stroke="#234756" stroke-width="3"/>
 <path d="M1 70L26 43V51L1 78M1 82L26 55V58L1 85" fill="#c5ece9" opacity=".27" stroke="none"/></g>`)}
 <path d="M1 122H56" stroke="#799894" stroke-width="2"/></g>`;
 const seats=x=>`<path d="M${x} 47v9q0 3 3 3h9v20h-15v-29z" fill="#34768e" stroke="#335772"/>`;
 const vent=x=>`<g transform="translate(${x} 0)" fill="#c7dcd5">
 <path d="M0 0V-8l9-4H112l16 9v7z" fill="#d9e6df"/><path d="M0-8l34-19 10-3h98l17 10-31 17-16-9H9z" fill="#f4f7ef"/>
 ${series(4,i=>`<path d="M${17+i*23}-13l24-13h18L${35+i*23}-13z" fill="#5e8184" stroke-width=".6"/>`)}
 <path d="M128-3l31-17v6L128 4z" fill="#99b2b1"/></g>`;
 const dashes=[0,167.5,477.5,600];
 return `<div class="drawing"><svg viewBox="0 0 800 417" role="img" aria-label="侧前方示意图，沿车长标出后悬 3.35 米、轴距 6.20 米、前悬 2.45 米，图形其余部分为示意">
 <defs>
 <linearGradient id="skin" x2="0" y2="1"><stop stop-color="#1ebfae"/><stop offset="1" stop-color="#009d96"/></linearGradient>
 <linearGradient id="pane" x2=".2" y2="1"><stop stop-color="#264354"/><stop offset=".64" stop-color="#3e6973"/><stop offset="1" stop-color="#254e5a"/></linearGradient>
 <linearGradient id="glare" x2=".7" y2="1"><stop stop-color="#bfd9d9" stop-opacity=".33"/><stop offset="1" stop-color="#c6e2e6" stop-opacity=".05"/></linearGradient>
 <pattern id="led" width="3" height="2.8" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r=".91" fill="#ffba51" stroke="none"/></pattern>
 </defs>
 <g stroke="#719a93" stroke-width=".8" stroke-dasharray="4 5" opacity=".68"><path d="M6 226L671 339M17 301L324 156M416 399L788 222M13 93L769 221M262 14L788 103 M595 369L790 278"/></g>
 <path d="M21 253L632 357 775 294 155 191Z" fill="#345956" opacity=".13"/>
 <g stroke="#183c48" stroke-width="1.45" stroke-linejoin="round" stroke-linecap="round">
 <g class="shell">
 <path d="M48 93L145 47Q151 44 162 46L735 143Q746 144 747 154L640 204Z" fill="#f6f7ec"/>
 <path d="M65 91L157 49 727 145 638 187Z" fill="#c5dcd7" stroke="#93afae"/>
 <path d="M86 89L156 57 708 150 640 183Z" fill="#f5f8ef" stroke="#b1c8c5"/>
 <path d="M277 83L276 75l26-12L414 83v8l-27 11Z" fill="#bdd0ce"/>
 <path d="M276 75l26-12 112 20-27 11Z" fill="#f8faf3"/>
 <path d="M509 137L530 127 578 135 554 146Z" fill="#bcd7d4"/>
 <g transform="matrix(1 .17 0 1 63 81)">${vent(35)}${vent(350)}</g>
 </g>
 <g transform="matrix(1 .17 0 1 40 98)">
 <g class="shell">
 <path d="M0 11Q0-6 13-6H583Q599-6 600 8V134Q600 140 595 140H508V130a30 30 0 0 0-61 0v10H198v-11a30.5 30.5 0 0 0-61 0v11H5Q0 140 0 134Z" fill="url(#skin)"/>
 <path d="M2 16Q2-3 16-3H587Q598-3 598 10" fill="none" stroke="#7ee3ca" stroke-width="3.5"/>
 <path d="M5 77V13Q5 6 11 6H590Q596 6 596 14V91L581 81H8Z" fill="#1a3543"/>
 ${[[10,31],[47,82],[134,81],[220,44],[331,49],[385,61],[451,58],[515,20],[580,14]].map(([x,w])=>
 `<rect x="${x}" y="11" width="${w}" height="65" rx="2.1" fill="url(#pane)"/>`).join('')}
 ${[51,137,222,333,387,453].map(x=>`<path d="M${x} 14V72" stroke="#d4a55c" stroke-width="1.6"/>`).join('')}
 ${[55,74,98,142,163,190,232,340,364,402,425,457,485].map(seats).join('')}
 <g fill="#1d3343"><rect x="119" y="11" width="63" height="65"/><rect x="446" y="11" width="43" height="65"/></g>
 ${[46,182,382,488].map((x,i)=>`<path d="M${x} 25h${[83,33,64,21][i]} M${x+16} 12v13" stroke="#1d3c48" stroke-width="3"/>`).join('')}
 <path d="M11 9H123L74 77H11ZM258 9H199L151 77H206ZM483 9h-99l-47 68h98z" fill="url(#glare)" stroke="none"/>
 ${slide(267)}${slide(517)}
 <rect x="337" y="15" width="38" height="16" rx="1" fill="#193442"/><rect x="342" y="19" width="28" height="9" stroke="none" fill="url(#led)"/>
 <g fill="none" stroke-width="1.15" stroke="#22616a">
 <path d="M3 118H124V89H3M51 89V132M124 118V134H6 M134 138V126a33.5 33.5 0 0 1 67 0V138 M444 138V126a33.5 33.5 0 0 1 67 0V138 M198 134H261M329 134H444M202 89H259V128H203Z"/>
 ${series(7,i=>`<path d="M13 ${94+i*3.15}h24" stroke-width="1.7"/>`)}
 </g>
 ${[8,104,251,331,427,506,588].map(x=>`<rect x="${x}" y="${x===506?91:123}" width="6" height="3" rx="1.5" fill="#ffb759" stroke-width=".65"/>`).join('')}
 <path d="M510 89h-11" stroke="#eef1e9" stroke-width="1.8"/>
 <path d="M0 82v19h5V82Z" fill="#ec7650"/>
 <g fill="#e5f7df" stroke="none"><text x="344" y="110" font-size="11" font-weight="bold" letter-spacing=".5">MAIN-LINE</text>
 <path d="M415 111q1-18 16-16l-7 7h9l-8 14-4 2 2-10z"/><path d="M413 111q12-10 23-9l-20 11z" fill="#ffc369"/></g>
 </g>
 ${tyre(167.5,true)}${tyre(477.5,false)}
 <g class="chassis" opacity="0">
 <path d="M0 12V140H600V12Z M20 26H580V75H20Z" stroke-dasharray="4 3" fill="none"/>
 <path d="M0 99H600V106H0Z" fill="#31645e"/>
 ${[167.5,477.5].map(x=>`<g transform="translate(${x} 0)">
 <g transform="translate(89 -57)" fill="#d58638"><rect x="-38" y="22" width="76" height="76"/><path d="M-38 22l22-15h76L38 22Z" fill="#f3bd6f"/><path d="M38 22L60 7v76L38 98Z" fill="#8e5722"/></g>
 <path d="M0 128l91-52" stroke="#234d54" stroke-dasharray="5 5" stroke-width="2"/>
 <path fill="#f7b45e" d="M-38 22H38V96H-38Z"/><path d="M-38 22l22-15h76L38 22Z" fill="#ffe1b4"/><path d="M38 22L60 7v74L38 96Z" fill="#dc9134"/>
 ${series(5,i=>`<path d="M-27 ${68+4*i}h23"/>`)}
 </g>`).join('')}
 </g>

 <g stroke="#345c63" stroke-width="1.2">
 ${dashes.map((x,i)=>`<path d="M${x} ${i===0||i===3?142:124}V201" stroke-dasharray="4 3"/><path d="M${x-4} 184l8-9" stroke-width="2.2"/>`).join('')}
 <path d="M0 180H600"/>
 </g>
 <g fill="#234550" font-size="17" stroke="none" text-anchor="middle" font-weight="650">
 <text x="82" y="202">3.35 m</text><text x="322" y="202">6.20 m</text><text x="539" y="202">2.45 m</text></g>
 </g>
 <g class="shell" transform="matrix(1 -.466 0 1 640 200)">
 <path d="M-6 -4Q1-6 10-6H97Q107-6 108 8V135Q107 141 99 141H3Q-3 141-4 135Z" fill="#54cdbb"/>
 <path d="M-1 18Q-1 1 9 1H98Q105 1 105 11V88L89 101Q77 103 72 101Q50 95 28 101L17 100-1 89Z" fill="#152f3a"/>
 <path d="M3 15H101V85L89 95H13L3 86Z" fill="url(#pane)"/>
 <path d="M66 19l-40 71H4V72L33 19ZM87 19L46 93H33L74 19Z" stroke="none" fill="url(#glare)"/>
 <rect x="20" y="6" width="63" height="10" rx="2" stroke="none" fill="url(#led)"/>
 <path d="M7 91L42 69 M14 81L40 79 M60 86L98 73 M67 79H96" fill="none" stroke-width="2.1"/>
 <path d="M0 99Q19 103 29 113L21 119 4 115Z M106 99Q88 103 78 113L85 119 103 115Z" fill="#e7f5ef"/>
 <path d="M0 122H28L35 125H76L83 122H107" fill="none"/>
 <g fill="#43616a"><circle cx="10" cy="110" r="3.3"/><circle cx="95" cy="110" r="3.3"/>
 <path d="M9 130h14l4 4H6ZM95 130H81l-4 4h21Z"/></g>
 <ellipse cx="53" cy="113" rx="6.2" ry="4" fill="#24466d" stroke="#d9eef0" stroke-width="1.6"/>
 <rect x="43" y="129" width="21" height="8" rx="1" fill="#f8bd54"/>
 <path d="M2 15L-15 10V34M102 13L123 10V30" stroke="#142f38" stroke-width="3" fill="none"/>
 <rect x="-21" y="20" width="10" height="20" rx="3" fill="#30515d"/>
 <rect x="118" y="18" width="9" height="20" rx="3" fill="#30515d"/>
 </g>
 <g fill="none" stroke="#2a6265" stroke-width="1"><path d="M257 105l35-73h87"/><circle cx="257" cy="105" r="3" stroke-width="2" fill="#f1af48"/></g>
 <text x="299" y="24" font-size="14" font-weight="700" letter-spacing="1.25" stroke="none" fill="#234650">K9B  /  12.00 m</text>
 </g></svg></div>`
}
