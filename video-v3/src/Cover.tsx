import React from "react";
import { Img, staticFile, useVideoConfig } from "remotion";
import { Project } from "./types";
import { C, DISPLAY } from "./style";
import { ProjectEmblem } from "./Graphics";
import { FitLine, LayoutReport } from "./TextLayout";
export const GithubCover: React.FC<{ project: Project }> = ({ project }) => {
  const { width, height } = useVideoConfig(),
    portrait = height > width,
    k = width / 1280,
    wide = height / width < 0.65;
  return (
    <div
      style={{
        width,
        height,
        background: C.paper,
        color: C.ink,
        boxSizing: "border-box",
        padding: `${(portrait ? 130 : wide ? 60 : 80) * k}px ${100 * k}px`,
        display: "flex",
        flexDirection: "column",
        alignItems: "flex-start",
        justifyContent: "space-between",
        fontFamily: DISPLAY,
      }}
    >
      <LayoutReport />
      <div
        style={{
          display: "flex",
          flexDirection: "column",
          gap: portrait ? 16 : 5,
        }}
      >
        <FitLine
          name="cover-prefix"
          text="Github推荐"
          width={width - 200 * k}
          fontSize={(portrait ? 142 : 117) * k}
        />
        <FitLine
          name="cover-name"
          text={project.name}
          width={width - 200 * k}
          fontSize={(portrait ? 196 : 159) * k}
          color={C.green}
        />
        <div
          style={{
            width: 140 * k,
            height: 6 * k,
            background: C.green,
            borderRadius: 8,
            marginTop: 20 * k,
          }}
        />
      </div>
      <div
        style={{
          width: "100%",
          display: "flex",
          justifyContent: "center",
          paddingBottom: (portrait ? 80 : 6) * k,
        }}
      >
        {project.cover.visual === "project-logo" && project.cover.logoAsset ? (
          <Img
            src={staticFile(project.cover.logoAsset)}
            style={{ width: 300 * k, height: 300 * k, objectFit: "contain" }}
          />
        ) : (
          <ProjectEmblem
            symbol={project.cover.symbol}
            size={(portrait ? 430 : wide ? 240 : 360) * k}
          />
        )}
      </div>
    </div>
  );
};
