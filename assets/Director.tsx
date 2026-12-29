import React, {useLayoutEffect,useRef} from 'react';
import {AbsoluteFill, Audio, Img, Sequence, staticFile, useCurrentFrame, useVideoConfig} from 'remotion';
import './stage.js';

type Plan={width:number;height:number;duration:number;shots:{at:number}[];draw:(a:any)=>void};
type Draw=(c:CanvasRenderingContext2D,p:Plan,f:number,m:Record<string,CanvasImageSource>)=>void;
export const DirectedCanvas:React.FC<{plan:Plan;media?:Record<string,CanvasImageSource>;mix?:string}>=({plan,media={},mix})=>{
 const ref=useRef<HTMLCanvasElement>(null),frame=useCurrentFrame(),config=useVideoConfig();
 if(config.fps!==24||config.width!==plan.width||config.height!==plan.height)throw Error('请按项目设置画幅和 24fps');
 useLayoutEffect(()=>{(globalThis as unknown as {directorFrame:Draw}).directorFrame(ref.current!.getContext('2d')!,plan,frame,media)},[frame,media,plan]);
 return <AbsoluteFill><canvas width={plan.width} height={plan.height} ref={ref}/>{mix&&<Audio src={staticFile(mix)}/>}</AbsoluteFill>
};
export const Detail:React.FC<{file:string;zoom:number;origin:string;blur?:number}>=({file,zoom,origin,blur=0})=>
 <AbsoluteFill style={{overflow:'hidden'}}><Img src={staticFile(file)} style={{width:'100%',height:'100%',objectFit:'cover',transform:'scale('+zoom+')',transformOrigin:origin,filter:'blur('+blur+'px)'}}/></AbsoluteFill>;
export const Cue:React.FC<{at:number;until:number;children:React.ReactNode}>=({at,until,children})=>
 <Sequence from={Math.round(at*24)} durationInFrames={Math.max(1,Math.round(until*24)-Math.round(at*24))}>{children}</Sequence>;
