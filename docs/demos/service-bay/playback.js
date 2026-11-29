function pauseWhenHidden(video){
  document.addEventListener('visibilitychange',()=>{if(document.hidden)video.pause()});
}

function followVideo(video, display){
  const update=()=>display(video.currentTime);
  video.addEventListener('seeked',update);
  if(video.requestVideoFrameCallback){
    function frame(_,metadata){
      display(video.paused ? video.currentTime : metadata.mediaTime);
      video.requestVideoFrameCallback(frame);
    }
    video.requestVideoFrameCallback(frame);
  }else{
    video.addEventListener('timeupdate',update);
  }
  pauseWhenHidden(video);
}
