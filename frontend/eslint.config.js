import js from "@eslint/js";
import { defineConfig, globalIgnores } from "eslint/config";
import reactHooks from "eslint-plugin-react-hooks";
import reactRefresh from "eslint-plugin-react-refresh";
import globals from "globals";
import tseslint from "typescript-eslint";

// Type checking stays with `tsc`; this catches what the compiler does not —
// hook rules above all, whose violations compile fine and fail at runtime.
export default defineConfig([
  globalIgnores(["dist"]),
  {
    files: ["**/*.{ts,tsx}"],
    extends: [
      js.configs.recommended,
      tseslint.configs.recommended,
      reactHooks.configs.flat.recommended,
      reactRefresh.configs.vite,
    ],
    languageOptions: {
      globals: globals.browser,
    },
    rules: {
      // Warnings, not errors, until they are worked off:
      // - Pages export pure helpers next to their component so tests can
      //   reach them. That only costs hot reload a full refresh.
      // - Data is fetched in an effect that sets a loading flag. Moving it to
      //   route loaders removes the pattern; that is its own change.
      "react-refresh/only-export-components": "warn",
      "react-hooks/set-state-in-effect": "warn",
    },
  },
]);
