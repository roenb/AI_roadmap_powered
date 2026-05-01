const resolvePath = (obj, path, defaultValue = undefined) => {
  const parts = path.split(/[.,\[\]]+/).filter(Boolean);
  return (
    parts.reduce(
      (res, key) => (res !== null && res !== undefined ? res[key] : undefined),
      obj,
    ) ?? defaultValue
  );
};

const setNestedProperty = (obj, path, value) => {
  const parts = path.split(".");
  let current = obj;
  for (let i = 0; i < parts.length; i++) {
    const part = parts[i];
    if (i === parts.length - 1) {
      current[part] = value;
    } else {
      if (
        !current[part] ||
        typeof current[part] !== "object" ||
        Array.isArray(current[part])
      ) {
        current[part] = {};
      }
      current = current[part];
    }
  }
};

const substituteGlobalVariables = (payload, globalVariables) => {
  let payloadString = JSON.stringify(payload);
  for (const key in globalVariables) {
    if (Object.prototype.hasOwnProperty.call(globalVariables, key)) {
      const placeholder = `{{project.global.${key}}}`;
      const value = globalVariables[key];
      payloadString = payloadString.replace(
        new RegExp(placeholder, "g"),
        String(value),
      );
    }
  }
  return JSON.parse(payloadString);
};

const mapPayload = (
  testDataSchema,
  toolContext,
  globalVariables = {},
) => {
  const mappedPayload = {};

  // 1. Static/Hardcoded values from Schema
  if (testDataSchema.staticData) {
    Object.assign(mappedPayload, testDataSchema.staticData);
  }

  // 2. Dynamic Mapping from Tool Context
  if (testDataSchema.dynamicMapping) {
    Object.entries(testDataSchema.dynamicMapping).forEach(([targetJsonPath, source]) => {
      const { sourcePath, stringify } = source;
      let valueToMap;

      if (sourcePath.startsWith("global.")) {
        const globalKey = sourcePath.split(".")[1];
        valueToMap = globalVariables[globalKey];
      } else {
        // Resolve from toolContext (inputs, user data, etc.)
        valueToMap = resolvePath(toolContext, sourcePath);

        if (valueToMap === undefined) {
           // Fallback logic for common fields if exact path missing
           if (sourcePath === "contact.email" && toolContext.email) valueToMap = toolContext.email;
           if (sourcePath === "contact.name" && toolContext.name) valueToMap = toolContext.name;
        }
      }

      if (
        stringify &&
        typeof valueToMap === "object" &&
        valueToMap !== null &&
        !Array.isArray(valueToMap)
      ) {
        valueToMap = JSON.stringify(valueToMap).replace(/"/g, '\\"');
      } else if (stringify && Array.isArray(valueToMap)) {
        valueToMap = JSON.stringify(
          valueToMap.map((item) =>
            typeof item === "object" ? JSON.stringify(item) : item,
          ),
        ).replace(/"/g, '\\"');
      }

      if (valueToMap !== undefined) {
        setNestedProperty(mappedPayload, targetJsonPath, valueToMap);
      }
    });
  } else {
    if (mappedPayload.email && toolContext.contact?.email) {
      mappedPayload.email = toolContext.contact.email;
    }
    if (mappedPayload.name && toolContext.contact?.name) {
      mappedPayload.name = toolContext.contact.name;
    }
    if (mappedPayload.companyName && toolContext.company?.name) {
      mappedPayload.companyName = toolContext.company.name;
    }
    if (mappedPayload.user_id && toolContext.user?.id) {
      mappedPayload.user_id = toolContext.user.id;
    }
    if (mappedPayload.prompt && toolContext.userInput?.prompt) {
      mappedPayload.prompt = toolContext.userInput.prompt;
    }
    if (
      mappedPayload.api_key &&
      resolvePath(toolContext, "user.integrations.openai_api_key")
    ) {
        mappedPayload.api_key = resolvePath(toolContext, "user.integrations.openai_api_key");
    }
  }

  // 3. Global Variable Substitution (Last pass to catch any placeholders)
  return substituteGlobalVariables(mappedPayload, globalVariables);
};

module.exports = { mapPayload };