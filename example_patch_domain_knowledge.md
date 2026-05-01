 Domain Knowledge for LLMs: Generating Valid Git Patch JSON (Enhanced)
🧠 Purpose
This document defines how large language models (LLMs) must structure, format, and constrain Git-compatible patch JSON for safe ingestion by a custom apply_patches.py system. It also establishes the canonical code style and formatting design pattern that all generated new_code content and diff_content should adhere to.

✅ General JSON Patch Schema
Each patch must conform to this JSON structure:

JSON

{
  "patch_id": "UNIQUE-ID",
  "description": "Brief summary of the change.",
  "created_at": "2025-06-25T15:00:00Z",
  "changes": [
    {
      "file": "relative/path/to/file.ext",
      "modification_type": "create|update|delete",
      "language": "filetype (optional for create/update)",
      "new_code": "only if required — see below",
      "diff_content": "only if required — see below"
    }
  ]
}
🧩 Field Usage Rules (Strict One-of Logic)
Each patch entry inside changes[] must conform to exactly one of the following types:

🔹 A. Create File
JSON

"modification_type": "create"
Required: new_code

Forbidden: diff_content

🔹 B. Update File (Full Source Replacement)
JSON

"modification_type": "update"
Required: new_code

Forbidden: diff_content

🔹 C. Update File (Unified Diff Format)
JSON

"modification_type": "update"
Required: diff_content (Git unified diff format)

Forbidden: new_code

🔹 D. Delete File
JSON

"modification_type": "delete"
Required: none

Forbidden: new_code, diff_content

❗ Enforced Mutual Exclusivity
Never include both new_code and diff_content in the same change entry.

If new_code is present, diff_content must be omitted.
If diff_content is present, new_code must be omitted.

Violation of this rule causes ingestion failures or logic errors in apply_patches.py.

🧠 LLM Prompt Guardrail
To prevent invalid patch generation, every prompt to the LLM must include:

⚠️ Important: Only include either "new_code" or "diff_content" per file change — never both. Including both fields will cause the patch to fail.

When generating diff_content for modification_type: 'update', you MUST base the diff on the current, canonical, 4-space indented version of the file. Do not use outdated or non-canonical versions of the file as your 'before' state for diff generation.

🧼 Patch Content Formatting Rules & Canonical Design Pattern
The following rules define the exact canonical formatting and style that new_code and the content within diff_content must adhere to. This is our "design pattern."

🚫 No Trailing Whitespace
All lines (including blank lines) must not have spaces or tabs after the last non-whitespace character (or after the prefix in diffs).

Avoid lines that consist only of whitespace; prefer empty lines (\n).

✅ Escaping Rules
Use \\n for newlines inside JSON string values.

Escape double quotes as \\".

Escape backslashes as \\\\.

📏 Recommended Line Length
Keep lines strictly ≤ 120 characters. Lines longer than this may be automatically wrapped, which could break diff application.

EOL (End of Line) Characters
All code and diff content must use Unix-style Line Endings (\n). CRLF (\r\n) and old Mac OS (\r) line endings are forbidden.

Indentation Style (Strict)
Always use 4 spaces for indentation. Tab characters (\t) are forbidden and will be automatically converted or cause mismatches.

The number of leading spaces must be consistent and reflect standard nesting levels (e.g., 0, 4, 8, 12 spaces).

📄 diff_content Format (Unified Diff) - Canonical Style
When modification_type is "update" and diff_content is used, the diff must adhere strictly to the Git unified diff format with the following canonical spacing:

Diff

--- a/relative/path/to/file
+++ b/relative/path/to/file
@@ -line,start +line,start @@ functionNameOrContext (optional)
 # Context line: Starts with a single space, followed by the line's exact content.
  context_line_with_its_own_4_space_indentation
 # Removed line: Starts with a dash, followed by the line's exact content.
-removed_line_with_its_own_4_space_indentation
 # Added line: Starts with a plus, followed by the line's exact content.
+added_line_with_its_own_4_space_indentation
 # Context line: Starts with a single space, followed by the line's exact content.
  another_context_line_with_its_own_4_space_indentation
File paths: Always use forward slashes / regardless of OS.

Prefix notation: Use a/ for original file, b/ for modified file.

Timestamps: Optional. If included, use ISO 8601 format (YYYY-MM-DD HH:MM:SS.ffffff +ZZZZ).

Binary files: Use Binary files a/path differ for non-text files.

Hunk Header Format: @@ -old_start,old_count +new_start,new_count @@.

Crucial for accuracy: When calculating old_start, old_count, new_start, and new_count, you MUST accurately reflect the exact line numbers and line counts of the context (lines starting with space), removed (lines starting with -), and added (lines starting with +) lines contained within that specific hunk.

old_start is the 1-based line number of the first original (context or removed) line shown in the hunk.

old_count is the total number of original lines (context + removed) in the hunk.

new_start is the 1-based line number of the first new (context or added) line shown in the hunk.

new_count is the total number of new lines (context + added) in the hunk.

Do NOT assume line numbers. Always calculate these precisely based on the entire, canonical source file provided as the 'before' state.

Context Lines (     ): Must start with exactly one space, followed by the canonical 4-space indentation of the code line. (e.g.,     <Box> for an indented line, or return (...) for a non-indented line).

Removed Lines (-): Must start with exactly one dash (-), followed by the canonical 4-space indentation of the code line. (e.g., -    const { canUseLLM = false } = useFeatureAccess() || {};).

Added Lines (+): Must start with exactly one plus sign (+), followed by the canonical 4-space indentation of the code line. (e.g., +    const featureAccessResult = useFeatureAccess();).

🛡 Patch Validation Recommendations
To ensure patches are correct, LLMs should be aware of and simulate the following checks:

Bash

# Validate JSON structure
jq . patch.json

# Dry-run patch application (should be clean after format rules are applied)
git apply --check --verbose patch.diff

# Check for trailing whitespace (should return no results)
grep -Pn '\s+$' patch.json # Or for the .diff file itself
grep -Pn '\s+$' patch.diff

# Check for mixed line endings (should return no results)
# (For a file: "file file.txt" or "text file.txt" means no mixed endings)
file patch.diff | grep -E 'CRLF|Macintosh'
📄 Example Patch Formats (Canonical Style)
1. Create a New File
Example: NEW_FILE_CREATE_EXAMPLE.json

JSON

{
  "patch_id": "STORY-0005-add-new-config-file",
  "description": "Creates a new configuration file for external service integration.",
  "created_at": "2025-06-25T15:00:00Z",
  "changes": [
    {
      "file": "config/external_services.json",
      "language": "json",
      "modification_type": "create",
      "new_code": "{\n    \"service_a\": {\n        \"enabled\": true,\n        \"endpoint\": \"https://api.example.com/v1\"\n    },\n    \"service_b\": {\n        \"enabled\": false\n    }\n}\n"
    }
  ]
}
2. Update an Existing File (Full Source Replacement)
Example: UPDATE_FULL_SOURCE_EXAMPLE.json

JSON

{
  "patch_id": "BUGFIX-0010-login-form-colors-v2",
  "description": "Refines text colors on the login form for better contrast and introduces a new constant for input borders.",
  "created_at": "2025-06-25T15:05:00Z",
  "changes": [
    {
      "file": "src/pages/login/index.jsx",
      "language": "javascript",
      "modification_type": "update",
      "new_code": "import React, { useState, useEffect, useCallback, useMemo } from 'react';\nimport dynamic from 'next/dynamic';\nimport {\n    Box, Button, Heading, Text, VStack, Center, Icon, Flex, Image as ChakraImage,\n    useColorModeValue, Link as ChakraLink, Spinner, Select, Divider, useToast,\n    FormControl, FormLabel, Input, InputGroup, InputRightElement, IconButton,\n} from '@chakra-ui/react';\nimport { ViewIcon, ViewOffIcon } from '@chakra-ui/icons';\nimport { FaCloud, FaServer, FaLaptopCode } from 'react-icons/fa';\nimport { useTranslation } from 'react-i18next';\nimport { useRouter } from 'next/router';\nimport NextLink from 'next/link';\nimport SYSTEM_CONFIG from '../../../config/system_config.json';\nimport { useLang } from '../../components/context/LangContext';\nimport { useAuth  } from "@context/AuthContext";\n\nconst ParticlesBackground = dynamic(() => import('../../components/ParticlesBackground'), {\n    ssr: false,\n});\n\nconst CustomLoginForm = () => {\n    const { t } = useTranslation(['login', 'error']);\n    const { login, loading: authLoading } = useAuth();\n    const toast = useToast();\n    const [username, setUsername] = useState('');\n    const [password, setPassword] = useState('');\n    const [showPassword, setShowPassword] = useState(false);\n    \n    // FIX: Set static light grey colors for readability on the dark login form background.\n    const formLabelColor = 'gray.200';\n    const placeholderColor = 'gray.400';\n    const inputTextColor = 'white'; // Color for text the user types\n    const inputBorderColor = useColorModeValue('gray.300', 'gray.600'); // NEW: Input border color constant\n\n    const handleSubmit = async (e) => {\n        e.preventDefault();\n        try {\n            await login(username, password);\n        } catch (error) {\n            toast({\n                title: t('login:failureTitle', 'Login Failed'),\n                description: error.message || t('error:genericApi'),\n                status: 'error',\n                duration: 5000,\n                isClosable: true,\n            });\n        }\n    };\n\n    return (\n        <form onSubmit={handleSubmit} style={{ width: '100%' }}>\n            <VStack spacing={4}>\n                <Text fontSize=\"md\" color={useColorModeValue('gray.300', 'gray.300')}>\n                    {t('login:localApiDescription')}\n                </Text>\n                <FormControl id=\"username\" isRequired>\n                    <FormLabel color={formLabelColor}>{t('login:username')}</FormLabel>\n                    <Input\n                        type=\"text\"\n                        value={username}\n                        onChange={(e) => setUsername(e.target.value)}\n                        placeholder={t('login:usernamePlaceholder')}\n                        borderColor={inputBorderColor}\n                        color={inputTextColor}\n                        _placeholder={{ color: placeholderColor }}\n                        autoComplete=\"username\"\n                    />\n                </FormControl>\n                <FormControl id=\"password\" isRequired>\n                    <FormLabel color={formLabelColor}>{t('login:password')}</FormLabel>\n                    <InputGroup>\n                        <Input\n                            type={showPassword ? 'text' : 'password'}\n                            value={password}\n                            onChange={(e) => setPassword(e.target.value)}\n                            placeholder={t('login:passwordPlaceholder')}\n                            borderColor={inputBorderColor}\n                            color={inputTextColor}\n                            _placeholder={{ color: placeholderColor }}\n                            autoComplete=\"current-password\"\n                        />\n                        <InputRightElement>\n                            <IconButton\n                                icon={showPassword ? <ViewOffIcon /> : <ViewIcon />}\n                                onClick={() => setShowPassword(!showPassword)}\n                                variant=\"ghost\"\n                                aria-label=\"Toggle password visibility\"\n                                color={formLabelColor}\n                            />\n                        </InputRightElement>\n                    </InputGroup>\n                </FormControl>\n                <Button type=\"submit\" colorScheme=\"brand\" isLoading={authLoading} width=\"full\" mt={4}>\n                    {t('login:loginButton')}\n                </Button>\n            </VStack>\n        </form>\n    );\n};\n\nexport default function LoginPage() {\n    const { t, i18n, ready } = useTranslation(['login', 'translation']);\n    const { lang, setLang, availableLangs, getLabel } = useLang();\n    const [isClient, setIsClient] = useState(false);\n    const [showLocalApiLoginForm, setShowLocalApiLoginForm] = useState(false);\n\n    const heroTextColor = useColorModeValue('gray.100', 'gray.100');\n    const heroSubTextColor = useColorModeValue('gray.300', 'gray.300');\n    const boxBgColor = useColorModeValue('rgba(10, 25, 47, 0.88)', 'rgba(10, 25, 47, 0.92)');\n    const linkColor = useColorModeValue('brand.500', 'blue.300');\n\n    useEffect(() => {\n        setIsClient(true);\n    }, []);\n\n    const appBaseUrl = process.env.NEXT_PUBLIC_APP_BASE_URL || 'http://localhost:3045';\n    const appRedirectUri = `${appBaseUrl}/callback`;\n\n    const constructAuthUrl = useCallback((ssoConfig) => {\n        if (!ssoConfig?.auth_url_base || !ssoConfig?.client_id || !ssoConfig?.extra_params_template) {\n            return null;\n        }\n        const populatedExtraParams = ssoConfig.extra_params_template.replace('{{CLIENT_ID}}', ssoConfig.client_id);\n        return `${ssoConfig.auth_url_base}?redirect_uri=${encodeURIComponent(appRedirectUri)}&${populatedExtraParams}`;\n    }, [appRedirectUri]);\n\n    const cloudAuthUrl = useMemo(() => constructAuthUrl(SYSTEM_CONFIG.oauthCloud), [constructAuthUrl]);\n    const deAuthUrl = useMemo(() => constructAuthUrl(SYSTEM_CONFIG.oauthDE), [constructAuthUrl]);\n    const localSsoAuthUrl = useMemo(() => constructAuthUrl(SYSTEM_CONFIG.oauthLocal), [constructAuthUrl]);\n\n    const enableSsoLogin = SYSTEM_CONFIG.frontend_config?.enable_sso_login === true;\n    const enableLocalApiLogin = SYSTEM_CONFIG.frontend_config?.enable_local_api_login === true;\n\n    const handleLanguageChange = (event) => setLang(event.target.value);\n\n    if (!isClient || !ready) {\n        return <Center minH=\"100vh\" bg=\"#001229\"><Spinner color=\"white\" size=\"xl\" /></Center>;\n    }\n\n    return (\n        <Flex direction=\"column\" minH=\"100vh\" bg=\"#001229\" color=\"white\" position=\"relative\" overflow=\"hidden\">\n            <ParticlesBackground imageSrc=\"/brain.png\" />\n            <Flex as=\"header\" width=\"full\" py={4} px={{ base: 4, md: 8 }} justifyContent=\"space-between\" alignItems=\"center\" position=\"absolute\" top={0} left={0} zIndex={10}>\n                <Flex align=\"center\">\n                    <ChakraImage src=\"/icon-192.png\" alt={t('appTitle', { ns: 'translation' })} boxSize=\"40px\" />\n                    <Heading as=\"h1\" size=\"md\" fontWeight=\"semibold\" ml={3} color=\"gray.100\">{t('appTitle', { ns: 'translation' })}</Heading>\n                </Flex>\n                <Box ml=\"auto\">\n                    <Select width=\"120px\" value={lang} onChange={handleLanguageChange} color=\"gray.100\" borderColor=\"gray.600\" bg=\"transparent\" _hover={{ borderColor: 'brand.500' }} _focus={{ borderColor: 'brand.500', boxShadow: 'none' }} sx={{ '& option': { color: 'gray.800', background: 'white' }, '_dark': { '& option': { color: 'white', background: 'gray.700' } } }}>\n                        {(availableLangs || []).map((lng) => (<option key={lng} value={lng}>{getLabel(lng)}</option>))}\n                    </Select>\n                </Box>\n            </Flex>\n            <Center flexGrow={1} position=\"relative\" zIndex={5} flexDirection=\"column\" px={4} py={8} mt={{ base: '80px', md: '100px' }}>\n                <Heading as=\"h1\" size={{ base: 'xl', md: '3xl' }} fontWeight=\"bold\" textAlign=\"center\" color={heroTextColor} letterSpacing=\"tight\">\n                    <Text as=\"span\" color=\"submitRed.300\">{t('login:heroHighlight1')}</Text> {t('login:heroText1')}\n                    <br />\n                    <Text as=\"span\" color=\"brand.300\">{t('login:heroHighlight2')}</Text> {t('login:heroText2')}\n                </Heading>\n                <Text fontSize={{ base: 'md', md: 'xl' }} color={heroSubTextColor} mt={5} mb={10} textAlign=\"center\" maxW=\"container.md\">\n                    {t('login:heroSubText')}\n                </Text>\n                <Box maxW=\"md\" w=\"full\" bg={boxBgColor} p={8} borderRadius=\"lg\" boxShadow=\"xl\" zIndex=\"1\">\n                    <VStack spacing={6}>\n                        <Heading as=\"h2\" size=\"lg\" fontWeight=\"semibold\" color=\"gray.100\">{t('login:signInTitle')}</Heading>\n                        { showLocalApiLoginForm ? (\n                            <>\n                                <CustomLoginForm />\n                                {enableSsoLogin && <Button variant=\"link\" color={linkColor} onClick={() => setShowLocalApiLoginForm(false)}>{t('login:backToSSO')}</Button>}\n                            </>\n                        ) : (\n                            <>\n                                {enableSsoLogin && <Text fontSize=\"md\" color={heroSubTextColor}>{t('login:ssoDescription')}</Text>}\n                                {enableSsoLogin && cloudAuthUrl && (\n                                    <Button as=\"a\" href={cloudAuthUrl} colorScheme=\"blue\" width=\"full\" size=\"lg\" leftIcon={<Icon as={FaCloud} />}>{t('login:loginWithCloud')}</Button>\n                                )}\n                                {enableSsoLogin && deAuthUrl && (\n                                    <Button as=\"a\" href={deAuthUrl} colorScheme=\"red\" width=\"full\" size=\"lg\" leftIcon={<Icon as={FaServer} />}>{t('login:loginWithDe')}</Button>\n                                )}\n                                {enableSsoLogin && localSsoAuthUrl && (\n                                    <Button as=\"a\" href={localSsoAuthUrl} colorScheme=\"purple\" width=\"full\" size=\"lg\" leftIcon={<Icon as={FaLaptopCode} />}>{t('login:loginWithSmarttasksLocalSso')}</Button>\n                                )}\n                                {enableSsoLogin && enableLocalApiLogin && (\n                                    <>\n                                        <Divider borderColor=\"gray.600\" />\n                                        <Button variant=\"outline\" colorScheme=\"gray\" width=\"full\" onClick={() => setShowLocalApiLoginForm(true)}>{t('login:loginWithUsernamePassword')}</Button>\n                                    </>\n                                )}\n                                {!enableSsoLogin && enableLocalApiLogin && <CustomLoginForm />}\n                            </>\n                        )}\n                        {!enableSsoLogin && !enableLocalApiLogin && (\n                            <Text color=\"red.300\">{t('login:noLoginMethodsEnabled')}</Text>\n                        )}\n                        <NextLink href=\"/register\" passHref>\n                            <ChakraLink color={linkColor} fontSize=\"sm\" mt={4}>{t('login:noAccountPrompt')} {t('login:createAccount')}</ChakraLink>\n                        </NextLink>\n                        <NextLink href=\"/forgot-password\" passHref>\n                            <ChakraLink color={linkColor} fontSize=\"sm\">{t('login:forgotPasswordLink')}</ChakraLink>\n                        </NextLink>\n                    </VStack>\n                </Box>\n            </Center>\n        </Flex>\n    );\n}\n"
    }
  ]
}
3. Update an Existing File (Unified Diff Patch)
Example: UPDATE_UNIFIED_DIFF_EXAMPLE.json

JSON

{
  "patch_id": "BUGFIX-0011-login-form-spacing-fix",
  "description": "Adjusts vertical spacing in the login form to improve visual alignment between form elements.",
  "created_at": "2025-06-25T15:10:00Z",
  "changes": [
    {
      "file": "src/pages/login/index.jsx",
      "language": "javascript",
      "modification_type": "update",
      "diff_content": "--- a/src/pages/login/index.jsx\t2025-06-25 10:30:00.000000000 +0000\n+++ b/src/pages/login/index.jsx\t2025-06-25 10:35:00.000000000 +0000\n@@ -53,7 +53,7 @@\n     return (\n         <form onSubmit={handleSubmit} style={{ width: '100%' }}>\n             <VStack spacing={4}>\n-                <Text fontSize=\"md\" color={useColorModeValue('gray.300', 'gray.300')}>\n+                <Text fontSize=\"md\" color={useColorModeValue('gray.300', 'gray.300')} mb={2}>\n                     {t('login:localApiDescription')}\n                 </Text>\n                 </FormControl>\n@@ -87,7 +87,7 @@\n                             autoComplete=\"current-password\"\n                         />\n                         <InputRightElement>\n-                            <IconButton\n+                            <IconButton size=\"sm\" // Reduced size for better fit\n                                 icon={showPassword ? <ViewOffIcon /> : <ViewIcon />} \n                                 onClick={() => setShowPassword(!showPassword)}\n                                 variant=\"ghost\"\n"
    }
  ]
}
4. Delete an Existing File
Example: FILE_DELETE_EXAMPLE.json

JSON

{
  "patch_id": "CLEANUP-0001-remove-old-feature-flag",
  "description": "Removes an outdated feature flag configuration file.",
  "created_at": "2025-06-25T15:15:00Z",
  "changes": [
    {
      "file": "config/old_feature_flag.json",
      "modification_type": "delete"
    }
  ]
}