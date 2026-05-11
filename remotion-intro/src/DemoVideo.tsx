import React from "react";
import {
  AbsoluteFill,
  Sequence,
  useCurrentFrame,
  useVideoConfig,
  interpolate,
  staticFile,
} from "remotion";
import { Video } from "@remotion/media";

// Seconds to frames helper
const s = (fps: number, sec: number) => Math.round(sec * fps);

// -----------------------------------------------------------------------
// Shared components
// -----------------------------------------------------------------------

const FadeIn: React.FC<{
  children: React.ReactNode;
  durationFrames?: number;
}> = ({ children, durationFrames = 15 }) => {
  const frame = useCurrentFrame();
  const opacity = interpolate(frame, [0, durationFrames], [0, 1], {
    extrapolateRight: "clamp",
  });
  return <div style={{ opacity }}>{children}</div>;
};

const StepBadge: React.FC<{ step: number; label: string; color?: string }> = ({
  step,
  label,
  color = "#2563eb",
}) => (
  <div
    style={{
      display: "inline-flex",
      alignItems: "center",
      gap: 24,
      background: "rgba(0,0,0,0.82)",
      border: `6px solid ${color}`,
      borderRadius: 24,
      padding: "28px 48px",
      backdropFilter: "blur(6px)",
      boxShadow: "0 10px 40px rgba(0,0,0,0.5)",
    }}
  >
    <div
      style={{
        width: 104,
        height: 104,
        borderRadius: "50%",
        background: color,
        display: "flex",
        alignItems: "center",
        justifyContent: "center",
        fontWeight: 900,
        fontSize: 60,
        color: "#fff",
        flexShrink: 0,
      }}
    >
      {step}
    </div>
    <span
      style={{
        color: "#fff",
        fontSize: 68,
        fontWeight: 800,
        lineHeight: 1.2,
        letterSpacing: -0.5,
      }}
    >
      {label}
    </span>
  </div>
);

const Caption: React.FC<{ text: string; sub?: string }> = ({ text, sub }) => (
  <div
    style={{
      background: "rgba(0,0,0,0.78)",
      borderRadius: 20,
      padding: "36px 56px",
      maxWidth: 1480,
      textAlign: "center",
      boxShadow: "0 10px 40px rgba(0,0,0,0.5)",
    }}
  >
    <div
      style={{
        color: "#fff",
        fontSize: 72,
        fontWeight: 800,
        lineHeight: 1.25,
        letterSpacing: -0.5,
      }}
    >
      {text}
    </div>
    {sub && (
      <div
        style={{
          color: "#cbd5e1",
          fontSize: 48,
          fontWeight: 500,
          marginTop: 20,
          lineHeight: 1.35,
        }}
      >
        {sub}
      </div>
    )}
  </div>
);

const TitleCard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const scale = interpolate(frame, [0, s(fps, 0.5)], [0.9, 1], {
    extrapolateRight: "clamp",
  });
  const opacity = interpolate(frame, [0, s(fps, 0.4)], [0, 1], {
    extrapolateRight: "clamp",
  });
  return (
    <AbsoluteFill
      style={{
        background: "rgba(0,0,0,0.55)",
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        gap: 20,
      }}
    >
      <div
        style={{
          opacity,
          transform: `scale(${scale})`,
          textAlign: "center",
          padding: "0 80px",
        }}
      >
        <div
          style={{
            color: "#fff",
            fontSize: 150,
            fontWeight: 900,
            letterSpacing: -3,
            lineHeight: 1.1,
            textShadow: "0 6px 30px rgba(0,0,0,0.7)",
          }}
        >
          類似図面検索 PoC
        </div>
        <div
          style={{
            color: "#93c5fd",
            fontSize: 62,
            marginTop: 40,
            fontWeight: 600,
            lineHeight: 1.3,
          }}
        >
          Gemini Embedding 2
          <br />+ ChromaDB + Streamlit
        </div>
      </div>
    </AbsoluteFill>
  );
};

// -----------------------------------------------------------------------
// Overlay layer: placed on top of video with pointer-events: none
// -----------------------------------------------------------------------

const Overlay: React.FC<{
  step: number;
  label: string;
  caption: string;
  captionSub?: string;
  color?: string;
}> = ({ step, label, caption, captionSub, color }) => (
  <AbsoluteFill style={{ pointerEvents: "none" }}>
    <FadeIn>
      {/* Top badge */}
      <div
        style={{
          position: "absolute",
          top: 60,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
        }}
      >
        <StepBadge step={step} label={label} color={color} />
      </div>
      {/* Bottom caption */}
      <div
        style={{
          position: "absolute",
          bottom: 80,
          left: 0,
          right: 0,
          display: "flex",
          justifyContent: "center",
          padding: "0 60px",
        }}
      >
        <Caption text={caption} sub={captionSub} />
      </div>
    </FadeIn>
  </AbsoluteFill>
);

// -----------------------------------------------------------------------
// Main composition
// -----------------------------------------------------------------------

export const DemoVideo: React.FC = () => {
  const { fps } = useVideoConfig();

  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {/* Base video */}
      <Video
        src={staticFile("demo.mp4")}
        style={{ width: "100%", height: "100%" }}
      />

      {/* 0-3s: Title card */}
      <Sequence from={0} durationInFrames={s(fps, 3)}>
        <TitleCard />
      </Sequence>

      {/* 3-7s: ① 検索タブを表示 */}
      <Sequence from={s(fps, 3)} durationInFrames={s(fps, 4)}>
        <Overlay
          step={1}
          label="検索タブを開く"
          caption="「検索」タブを選択"
          captionSub="類似検索の起点となる画面"
          color="#2563eb"
        />
      </Sequence>

      {/* 7-11s: ② 参照方式を選択 */}
      <Sequence from={s(fps, 7)} durationInFrames={s(fps, 4)}>
        <Overlay
          step={2}
          label="参照方式を選択"
          caption="「登録済み図面を選んで検索」を選択"
          captionSub="アップロード不要で既存の登録図面を参照"
          color="#7c3aed"
        />
      </Sequence>

      {/* 11-15s: ③ ドロップダウンを開く */}
      <Sequence from={s(fps, 11)} durationInFrames={s(fps, 4)}>
        <Overlay
          step={3}
          label="ドロップダウンを開く"
          caption="登録済み図面リストをドロップダウンで確認"
          color="#0891b2"
        />
      </Sequence>

      {/* 15-19s: ④ 図面を選択 */}
      <Sequence from={s(fps, 15)} durationInFrames={s(fps, 4)}>
        <Overlay
          step={4}
          label="図面を選択"
          caption="オイルシール図面を参照図面として指定"
          captionSub="ファイル名でフィルタリングも可能"
          color="#059669"
        />
      </Sequence>

      {/* 19-29s: ⑤ 検索実行・計算中 */}
      <Sequence from={s(fps, 19)} durationInFrames={s(fps, 10)}>
        <Overlay
          step={5}
          label="類似検索を実行"
          caption="Gemini Embedding 2 でベクトル類似度を計算中..."
          captionSub="ChromaDB でコサイン類似度による Top-K 検索"
          color="#d97706"
        />
      </Sequence>

      {/* 29-40s: ⑥ 結果表示 */}
      <Sequence from={s(fps, 29)} durationInFrames={s(fps, 11)}>
        <Overlay
          step={6}
          label="類似候補を表示"
          caption="類似度スコア付きで候補図面を一覧表示"
          captionSub="左: 参照図面 / 右: 類似候補 — 拡大比較も可能"
          color="#16a34a"
        />
      </Sequence>
    </AbsoluteFill>
  );
};
