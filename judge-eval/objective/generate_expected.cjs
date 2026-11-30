// 독립 기준: 앱 모듈을 읽거나 import하지 않는다.
const fs=require('fs');
const {Generations,Pokemon,Move,calculate}=require('@smogon/calc');
const version=require('@smogon/calc/package.json').version;
const gen=Generations.get(9);
function build(name,nature='Hardy',sp={},item='',stage=0){return {name,nature,sp,item,stage,ability:'',types:gen.species.get(name.toLowerCase().replace(/[^a-z0-9]/g,'')).types,base:gen.species.get(name.toLowerCase().replace(/[^a-z0-9]/g,'' )).baseStats};}
function poke(b){const evs=Object.fromEntries(Object.entries(b.sp).map(([k,v])=>[k,v?8*v-4:0]));return new Pokemon(gen,b.name,{level:50,nature:b.nature,evs,item:b.item,ability:'',boosts:{spe:b.stage}});}
let cases=[];
function speed(id,b){let v=poke(b).stats.spe; if(b.stage>=0)v=Math.floor(v*(2+b.stage)/2);else v=Math.floor(v*2/(2-b.stage));if(b.item==='Choice Scarf')v=Math.floor(v*1.5);cases.push({id,kind:'speed',attacker:b,expected:v});}
speed('S01',build('Sneasler','Jolly',{spe:32}));
speed('S02',build('Gengar','Timid',{spe:32}));
speed('S03',build('Garchomp','Jolly',{spe:32}));
speed('S04',build('Garchomp'));
speed('S05',build('Garchomp','Brave',{spe:1}));
speed('S06',build('Garchomp','Jolly',{spe:32},'Choice Scarf'));
speed('S07',build('Garchomp','Jolly',{spe:32},'',1));
speed('S08',build('Garchomp','Jolly',{spe:32},'',-1));
function dmg(id,a,d,name){let m=new Move(gen,name),r=calculate(gen,poke(a),poke(d),m);cases.push({id,kind:'damage',attacker:a,defender:d,move:{name,key:name.toLowerCase().replaceAll(' ','-'),power:m.bp,type:m.type,category:m.category,effectiveness:d.types.reduce((v,t)=>v*gen.types.get(m.type.toLowerCase()).effectiveness[t],1)},expected:typeof r.damage==='number'?Array(16).fill(r.damage):r.damage});}
const sn=()=>build('Sneasler','Jolly',{atk:32,spe:32}),gc=()=>build('Garchomp','Jolly',{atk:32,spe:32});
dmg('D01',sn(),gc(),'Close Combat');
dmg('D02',sn(),build('Gengar'),'Throat Chop');
dmg('D03',gc(),build('Dragonite'),'Ice Fang');
dmg('D04',build('Gengar','Timid',{spa:32}),build('Garchomp'),'Shadow Ball');
dmg('D05',build('Gengar','Timid',{spa:32}),build('Snorlax'),'Shadow Ball');
dmg('D06',build('Charizard','Modest',{spa:32}),build('Blastoise'),'Flamethrower');
dmg('D07',build('Charizard','Modest',{spa:32}),build('Scizor'),'Flamethrower');
dmg('D08',build('Garchomp','Jolly',{atk:32},'Choice Band'),build('Snorlax'),'Earthquake');
dmg('D09',build('Gengar','Timid',{spa:32},'Life Orb'),build('Garchomp'),'Shadow Ball');
dmg('D10',gc(),build('Gengar'),'Earthquake');
for(const c of cases)c.source={calculator:'@smogon/calc',version,generation:9,stat_formula:'Pokemon Showdown Champions statModify, 2026-11-30 조회',url:'https://raw.githubusercontent.com/smogon/pokemon-showdown/master/data/mods/champions/scripts.ts',conversion:'레벨50 IV31; SP=0 → EV0, SP>0 → EV=8*SP-4. 특성 없음, 싱글, 날씨/급소/화상 없음.'};
fs.writeFileSync(__dirname+'/cases.yaml',JSON.stringify({schema_version:1,cases},null,2)+'\n');
console.log('독립 기대값 저장:',cases.length,'계산기 버전:',version);
