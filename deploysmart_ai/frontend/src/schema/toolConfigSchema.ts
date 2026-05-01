import { z } from "zod";

/**
 * toolConfigSchema defines the structural requirements for AGI tools.
 * Includes mandatory backpropagation settings for model magnification [2025-12-30].
 */
export const toolConfigSchema = z.object({
  toolName: z.string().min(1, "Tool name is required"),
  version: z.string().regex(/^\\d+\\.\\d+\\.\\d+$/, "Must follow semver format"),
  
  // AGI Magnification Settings
  capabilities: z.object({
    backprop_enabled: z.boolean().default(true),
    magnification_ratio: z.number().min(1.0).max(5.0).default(1.2),
    neural_link_depth: z.enum(["shallow", "medium", "deep"]).default("medium"),
  }),

  // Resource constraints for local compute
  constraints: z.object({
    max_memory_mb: z.number().positive(),
    allow_offline_sync: z.boolean().default(true),
  }),

  // Metadata for the Pipeline Architect
  metadata: z.record(z.string(), z.any()).optional(),
});

export type ToolConfig = z.infer<typeof toolConfigSchema>;

/**
 * Validates a tool configuration against the AGI magnification standards.
 */
export const validateToolConfig = (config: unknown): ToolConfig => {
  const result = toolConfigSchema.safeParse(config);
  if (!result.success) {
    console.error("[SCHEMA] Tool Configuration Invalid:", result.error.format());
    throw new Error("Neural Tool Configuration failed validation.");
  }
  return result.data;
};