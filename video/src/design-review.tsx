// An isolated layout specimen. It imports no episode, evidence or narration.
import "./index.css";
import {AbsoluteFill, Composition, registerRoot, useCurrentFrame} from "remotion";
import {BoardBackground, StoryBoard, TopicOverview} from "./NewsBoard";
import {NewsCover, type NewsCoverData} from "./NewsCover";
import {NewsHeadline} from "./NewsHeadline";

const topics = [
  {chapter: "a", short: "GPT-Astra", blurb: "最强变化放在这里，一句话说明与你的关系。", color: "#246bc1"},
  {chapter: "b", short: "Qoder", blurb: "讲清具体动作，再补影响使用的关键条件。", color: "#ad5140"},
  {chapter: "c", short: "Grok Bot", blurb: "保留可读的新闻要点，不把整段旁白搬上来。", color: "#277968"},
  {chapter: "d", short: "Claude", blurb: "传闻明确标识状态，讲述与证据同步。", color: "#8551b0"},
];
const DesignMotion = () => {
  const frame = useCurrentFrame();
  return <AbsoluteFill style={{fontFamily: '"Microsoft YaHei", Arial, sans-serif', color: "#202b3e"}}>
    <BoardBackground />
    <div style={{position: "absolute", top: 72, left: 60, right: 60, textAlign: "center", fontSize: 30, fontWeight: 800}}>AI 资源速递</div>
    <NewsHeadline intro={frame < 90} lines={frame < 90 ? ["今天 AI 圈", "这几件事值得看"] : ["ChatGPT 调整使用额度"]} />
    {frame < 90 ? <TopicOverview topics={topics} frame={frame} totalFrames={90} /> : <>
      <StoryBoard accent="#246bc1" frame={frame - 90} activeIndex={frame < 140 ? 0 : 1} blocks={[
        {title: "额度怎么变", body: "这里写已经核验的额度变化，以及何时生效。"},
        {title: "谁受影响", body: "这里写涉及哪些套餐，以及需要说明的使用条件。"},
      ]} />
    </>}
    <div style={{position: "absolute", left: 60, right: 120, bottom: 250, borderRadius: 22, backgroundColor: "#101d30", padding: 24, fontSize: 44, lineHeight: 1.3, textAlign: "center", color: "white", zIndex: 100}}>字幕区域抬高，避开底部操作区</div>
    <div style={{position: "absolute", left: 60, bottom: 100, fontSize: 24, color: "#536e8d", zIndex: 120}}>版式演示 · 文本非新闻 · 无正式旁白</div>
  </AbsoluteFill>;
};
const cover: NewsCoverData = {brand: "AI 资源速递", date: "封面版式演示", titleLine1: "今天看什么", titleLine2: "重点放大看", subtitle: "纯淡蓝底 · 最多两个热点图标", icons: [
  {asset: "assets/openai-official-symbol.svg"}, {asset: "assets/claude-official-symbol.svg"},
]};
const Landscape = () => <NewsCover variant="landscape" data={cover} />;
const Portrait = () => <NewsCover variant="portrait" data={cover} />;
const Root = () => <>
  <Composition id="DailyDesignMotion" component={DesignMotion} durationInFrames={180} fps={30} width={1080} height={1920} />
  <Composition id="DailyCoverLandscape" component={Landscape} durationInFrames={1} fps={30} width={1280} height={720} />
  <Composition id="DailyCoverPortrait" component={Portrait} durationInFrames={1} fps={30} width={1080} height={1440} />
</>;
registerRoot(Root);
