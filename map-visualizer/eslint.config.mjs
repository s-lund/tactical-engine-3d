import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  // Locked standing-billboard & ground-picking invariants (docs/visualizer-invariants.md).
  {
    files: ["components/SpriteBillboard.tsx"],
    rules: {
      "no-restricted-syntax": [
        "error",
        {
          selector: "MemberExpression[object.name='THREE'][property.name='Sprite']",
          message:
            "Standing billboards must use yaw-only vertical THREE.Mesh planes, never THREE.Sprite (see docs/visualizer-invariants.md).",
        },
        {
          selector: "JSXOpeningElement[name.name='sprite']",
          message:
            "Standing billboards must use vertical <mesh> planes, never <sprite> (see docs/visualizer-invariants.md).",
        },
        {
          selector: "MemberExpression[object.name='camera'][property.name='quaternion']",
          message:
            "Standing billboards must use yaw-only rotation, never copy camera.quaternion (see docs/visualizer-invariants.md).",
        },
      ],
    },
  },
  {
    files: ["components/GridTiles.tsx"],
    rules: {
      "no-restricted-syntax": [
        "error",
        {
          selector: "JSXAttribute[name.name='onPointerOver']",
          message:
            "Tile hover/click picking uses ground-plane raycasting in GroundPointerTracker, not per-tile onPointerOver (see docs/visualizer-invariants.md).",
        },
      ],
    },
  },
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
    // scripts/verify.py builds into this folder while lint runs beside it.
    ".next-verify-*/**",
  ]),
]);

export default eslintConfig;
