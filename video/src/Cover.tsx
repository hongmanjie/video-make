import {Composition} from "remotion";
import {coverData} from "./cover-data";
import {NewsCover, type NewsCoverData} from "./NewsCover";
import {landscapeCoverSize, bilibili43CoverSize} from "./cover-layout.cjs";
const BILIBILI43 = bilibili43CoverSize();
const LANDSCAPE_WIDTH = 1280;
const LANDSCAPE_HEIGHT = 720;
const PORTRAIT_WIDTH = 1080;
const PORTRAIT_HEIGHT = 1440;
const CoverLandscape: React.FC<{data?: NewsCoverData}> = ({data = coverData as NewsCoverData}) => <NewsCover variant="landscape" data={data} />;
const CoverBilibili43: React.FC = () => <NewsCover variant="bilibili-4x3" data={coverData as NewsCoverData} />;
const CoverPortrait: React.FC = () => <NewsCover variant="portrait" data={coverData as NewsCoverData} />;

export const CoverComposition: React.FC = () => (
  <>
    <Composition
      id="AIResourceBriefCoverLandscape"
      component={CoverLandscape}
      durationInFrames={1}
      fps={30}
      width={LANDSCAPE_WIDTH}
      height={LANDSCAPE_HEIGHT}
      defaultProps={{data: coverData as NewsCoverData}}
      calculateMetadata={({props}: {props: {data?: NewsCoverData}}) => landscapeCoverSize(props.data as NewsCoverData)}
    />
    <Composition id="AIResourceBriefCoverBilibili43" component={CoverBilibili43} durationInFrames={1} fps={30} width={BILIBILI43.width} height={BILIBILI43.height} />
    <Composition
      id="AIResourceBriefCoverPortrait"
      component={CoverPortrait}
      durationInFrames={1}
      fps={30}
      width={PORTRAIT_WIDTH}
      height={PORTRAIT_HEIGHT}
    />
  </>
);
