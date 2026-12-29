import React from 'react';
import {AbsoluteFill, OffthreadVideo, useCurrentFrame, useVideoConfig, interpolate, spring} from 'remotion';

// 作为 Sequence 的子组件使用。src 传本地 staticFile，cut 与 timeline.json 一致。
type Props = {src: string; title: string; frames: number; startSeconds?: number; cut?: 'push'|'pull'; focus?: [number,number]; color?: string};
export const Shot: React.FC<Props> = ({src,title,frames,startSeconds=0,cut='push',focus=[.5,.5],color='#fff3d8'}) => {
  const t=useCurrentFrame();
  const {fps,width}=useVideoConfig();
  const progress=Math.min(1,t/Math.max(1,frames-1));
  const zoom=1+.055*(cut==='push'?progress:1-progress);
  const a=spring({fps,frame:t,config:{damping:22,stiffness:140}});
  const opacity=interpolate(t,[0,5,frames-4,frames],[0,1,1,0],{extrapolateLeft:'clamp',extrapolateRight:'clamp'});
  return <AbsoluteFill style={{overflow:'hidden',background:'#121619'}}>
    <OffthreadVideo muted src={src} startFrom={Math.round(startSeconds*fps)}
      style={{width:'100%',height:'100%',objectFit:'cover',transform:'scale('+zoom+')',transformOrigin:focus.map(n=>n*100+'%').join(' ')}}/>
    <AbsoluteFill style={{background:'linear-gradient(0deg,#060e1cb3,transparent 60%)'}}/>
    <div style={{position:'absolute',left:'7%',bottom:'16%',color,fontSize:width*.055,fontWeight:700,opacity,transform:'translateY('+((1-a)*25)+'px)'}}>{title}</div>
  </AbsoluteFill>;
};
