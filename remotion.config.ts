import {Config} from '@remotion/cli/config';
import episode from './episode.config.json';
const selected=process.env.AI_TOPIC_DATE ?? episode.activeDate;
if(!/^\d{4}-\d{2}-\d{2}(?:-\d+)?$/.test(selected))throw new Error('Select a real episode first');
Config.setPublicDir(selected+'/public');
Config.setBundleOutDir(selected+'/build');
Config.setVideoImageFormat('png');
Config.setOverwriteOutput(true);
