// Topic-specific teaching animations share observed speech timing, not slide layouts.
import {Weather,Encode} from './learning-motion/LanguageIntro';
import {Context,Candidate,Grow} from './learning-motion/LanguageMechanisms';
import {Sampling,Training,Inference,Verify,Recall} from './learning-motion/LanguagePractice';
export const llmScenes={
 'llm-weather':Weather,'llm-encode':Encode,'llm-context':Context,
 'llm-candidate':Candidate,'llm-sampling':Sampling,'llm-grow':Grow,
 'llm-training':Training,'llm-inference':Inference,'llm-verify':Verify,'llm-recall':Recall,
};
