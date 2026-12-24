// Calls display(frame) whenever the shown frame of a 16 fps clip changes.
function followVideo(video, display){
  let shown;
  const show=seconds=>{
    const next=Math.floor(seconds*16+.00001);
    if(next===shown)return;
    shown=next;
    display(next);
  };
  const update=()=>show(video.currentTime);
  video.addEventListener('seeked',update);
  if(video.requestVideoFrameCallback){
    function frame(_,metadata){
      show(video.paused ? video.currentTime : metadata.mediaTime);
      video.requestVideoFrameCallback(frame);
    }
    video.requestVideoFrameCallback(frame);
  }else{
    video.addEventListener('timeupdate',update);
  }
  document.addEventListener('visibilitychange',()=>{if(document.hidden)video.pause()});
}
