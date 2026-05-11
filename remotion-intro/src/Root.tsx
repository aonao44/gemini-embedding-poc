import React from "react";
import { Composition } from "remotion";
import { DemoVideo } from "./DemoVideo";

// 40 seconds @ 30fps
const DURATION_IN_FRAMES = 40 * 30;

export const RemotionRoot: React.FC = () => (
  <Composition
    id="DemoVideo"
    component={DemoVideo}
    durationInFrames={DURATION_IN_FRAMES}
    fps={30}
    width={1600}
    height={2200}
  />
);
