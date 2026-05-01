Okay, this is a crucial step for guiding your LLMs. You need clear, unambiguous examples of the JSON patch structure for each scenario: creating a file, updating a file with full new content, updating a file with a unified diff, and deleting a file.

Here are full examples of each patch format that you can provide to your LLMs as a guide:

-----

### **Guide for LLM Patch Generation Formats**

Your task is to generate JSON patch requests that adhere to the following structures. Each request will be processed by a sophisticated patch management system that supports both full file replacements and standard unified diff formats.

-----

### **1. Create a New File**

Use this format when you need to introduce an entirely new file into the codebase.

  * **`modification_type`**: Must be `"create"`.
  * **`new_code`**: Must contain the complete, entire content of the new file.
  * **`diff_content`**: **DO NOT** include this field for "create" operations. It will be ignored if present.

**Example: `NEW_FILE_CREATE_EXAMPLE.json`**

```json
{
  "patch_id": "STORY-0005-add-new-config-file",
  "description": "Creates a new configuration file for external service integration.",
  "created_at": "2025-06-25T15:00:00Z",
  "changes": [
    {
      "file": "config/external_services.json",
      "language": "json",
      "modification_type": "create",
      "new_code": "{\n  \"service_a\": {\n    \"enabled\": true,\n    \"endpoint\": \"https://api.example.com/v1\"\n  },\n  \"service_b\": {\n    \"enabled\": false\n  }\n}\n"
    }
  ]
}
```

-----

### **2. Update an Existing File (Full Source Replacement)**

Use this format when you need to update an existing file by providing its complete, new content. This is useful for large refactorings or when the LLM is given the entire file content and produces a completely rewritten version.

  * **`modification_type`**: Must be `"update"`.
  * **`new_code`**: Must contain the complete, entire content of the file after your changes.
  * **`diff_content`**: **DO NOT** include this field. If both `new_code` and `diff_content` are present, `diff_content` will be prioritized.

**Example: `UPDATE_FULL_SOURCE_EXAMPLE.json`**

```json
{
  "patch_id": "BUGFIX-0010-login-form-colors-v2",
  "description": "Refines text colors on the login form for better contrast and introduces a new constant for input borders.",
  "created_at": "2025-06-25T15:05:00Z",
  "changes": [
    {
      "file": "src/pages/login/index.jsx",
      "language": "javascript",
      "modification_type": "update",
      "new_code": "import React, { useState, useEffect, useCallback, useMemo } from 'react';\nimport dynamic from 'next/dynamic';\nimport {\n   Box, Button, Heading, Text, VStack, Center, Icon, Flex, Image as ChakraImage,\n   useColorModeValue, Link as ChakraLink, Spinner, Select, Divider, useToast,\n   FormControl, FormLabel, Input, InputGroup, InputRightElement, IconButton,\n} from '@chakra-ui/react';\nimport { ViewIcon, ViewOffIcon } from '@chakra-ui/icons';\nimport { FaCloud, FaServer, FaLaptopCode } from 'react-icons/fa';\nimport { useTranslation } from 'react-i18next';\nimport { useRouter } from 'next/router';\nimport NextLink from 'next/link';\nimport SYSTEM_CONFIG from '../../../config/system_config.json';\nimport { useLang } from '../../components/context/LangContext';\nimport { useAuth  } from "@context/AuthContext";\n\nconst ParticlesBackground = dynamic(() => import('../../components/ParticlesBackground'), {\n   ssr: false,\n});\n\nconst CustomLoginForm = () => {\n    const { t } = useTranslation(['login', 'error']);\n    const { login, loading: authLoading } = useAuth();\n    const toast = useToast();\n    const [username, setUsername] = useState('');\n    const [password, setPassword] = useState('');\n    const [showPassword, setShowPassword] = useState(false);\n    \n    // FIX: Set static light grey colors for readability on the dark login form background.\n    const formLabelColor = 'gray.200';\n    const placeholderColor = 'gray.400';\n    const inputTextColor = 'white'; // Color for text the user types\n    const inputBorderColor = useColorModeValue('gray.300', 'gray.600'); // NEW: Input border color constant\n\n    const handleSubmit = async (e) => {\n        e.preventDefault();\n        try {\n            await login(username, password);\n        } catch (error) {\n            toast({\n                title: t('login:failureTitle', 'Login Failed'),\n                description: error.message || t('error:genericApi'),\n                status: 'error',\n                duration: 5000,\n                isClosable: true,\n            });\n        }\n    };\n\n    return (\n        <form onSubmit={handleSubmit} style={{ width: '100%' }}>\n            <VStack spacing={4}>\n                <Text fontSize=\"md\" color={useColorModeValue('gray.300', 'gray.300')}>\n                    {t('login:localApiDescription')}\n                </Text>\n                <FormControl id=\"username\" isRequired>\n                    <FormLabel color={formLabelColor}>{t('login:username')}</FormLabel>\n                    <Input\n                        type=\"text\"\n                        value={username}\n                        onChange={(e) => setUsername(e.target.value)}\n                        placeholder={t('login:usernamePlaceholder')}\n                        borderColor={inputBorderColor}\n                        color={inputTextColor}\n                        _placeholder={{ color: placeholderColor }}\n                        autoComplete=\"username\"\n                    />\n                </FormControl>\n                <FormControl id=\"password\" isRequired>\n                    <FormLabel color={formLabelColor}>{t('login:password')}</FormLabel>\n                    <InputGroup>\n                        <Input\n                            type={showPassword ? 'text' : 'password'}\n                            value={password}\n                            onChange={(e) => setPassword(e.target.value)}\n                            placeholder={t('login:passwordPlaceholder')}\n                            borderColor={inputBorderColor}\n                            color={inputTextColor}\n                            _placeholder={{ color: placeholderColor }}\n                            autoComplete=\"current-password\"\n                        />\n                        <InputRightElement>\n                            <IconButton\n                                icon={showPassword ? <ViewOffIcon /> : <ViewIcon />}\n                                onClick={() => setShowPassword(!showPassword)}\n                                variant=\"ghost\"\n                                aria-label=\"Toggle password visibility\"\n                                color={formLabelColor}\n                            />\n                        </InputRightElement>\n                    </InputGroup>\n                </FormControl>\n                <Button type=\"submit\" colorScheme=\"brand\" isLoading={authLoading} width=\"full\" mt={4}>\n                    {t('login:loginButton')}\n                </Button>\n            </VStack>\n        </form>\n    );\n};\n\nexport default function LoginPage() {\n  const { t, i18n, ready } = useTranslation(['login', 'translation']);\n  const { lang, setLang, availableLangs, getLabel } = useLang();\n  const [isClient, setIsClient] = useState(false);\n  const [showLocalApiLoginForm, setShowLocalApiLoginForm] = useState(false);\n\n  const heroTextColor = useColorModeValue('gray.100', 'gray.100');\n  const heroSubTextColor = useColorModeValue('gray.300', 'gray.300');\n  const boxBgColor = useColorModeValue('rgba(10, 25, 47, 0.88)', 'rgba(10, 25, 47, 0.92)');\n  const linkColor = useColorModeValue('brand.500', 'blue.300');\n\n  useEffect(() => {\n    setIsClient(true);\n  }, []);\n\n  const appBaseUrl = process.env.NEXT_PUBLIC_APP_BASE_URL || 'http://localhost:3045';\n  const appRedirectUri = `${appBaseUrl}/callback`;\n\n  const constructAuthUrl = useCallback((ssoConfig) => {\n      if (!ssoConfig?.auth_url_base || !ssoConfig?.client_id || !ssoConfig?.extra_params_template) {\n        return null;\n      }\n      const populatedExtraParams = ssoConfig.extra_params_template.replace('{{CLIENT_ID}}', ssoConfig.client_id);\n      return `${ssoConfig.auth_url_base}?redirect_uri=${encodeURIComponent(appRedirectUri)}&${populatedExtraParams}`;\n    }, [appRedirectUri]);\n\n  const cloudAuthUrl = useMemo(() => constructAuthUrl(SYSTEM_CONFIG.oauthCloud), [constructAuthUrl]);\n  const deAuthUrl = useMemo(() => constructAuthUrl(SYSTEM_CONFIG.oauthDE), [constructAuthUrl]);\n  const localSsoAuthUrl = useMemo(() => constructAuthUrl(SYSTEM_CONFIG.oauthLocal), [constructAuthUrl]);\n\n  const enableSsoLogin = SYSTEM_CONFIG.frontend_config?.enable_sso_login === true;\n  const enableLocalApiLogin = SYSTEM_CONFIG.frontend_config?.enable_local_api_login === true;\n\n  const handleLanguageChange = (event) => setLang(event.target.value);\n\n  if (!isClient || !ready) {\n    return <Center minH=\"100vh\" bg=\"#001229\"><Spinner color=\"white\" size=\"xl\" /></Center>;\n  }\n\n  return (\n    <Flex direction=\"column\" minH=\"100vh\" bg=\"#001229\" color=\"white\" position=\"relative\" overflow=\"hidden\">\n      <ParticlesBackground imageSrc=\"/brain.png\" />\n      <Flex as=\"header\" width=\"full\" py={4} px={{ base: 4, md: 8 }} justifyContent=\"space-between\" alignItems=\"center\" position=\"absolute\" top={0} left={0} zIndex={10}>\n        <Flex align=\"center\">\n          <ChakraImage src=\"/icon-192.png\" alt={t('appTitle', { ns: 'translation' })} boxSize=\"40px\" />\n          <Heading as=\"h1\" size=\"md\" fontWeight=\"semibold\" ml={3} color=\"gray.100\">{t('appTitle', { ns: 'translation' })}</Heading>\n        </Flex>\n        <Box ml=\"auto\">\n          <Select width=\"120px\" value={lang} onChange={handleLanguageChange} color=\"gray.100\" borderColor=\"gray.600\" bg=\"transparent\" _hover={{ borderColor: 'brand.500' }} _focus={{ borderColor: 'brand.500', boxShadow: 'none' }} sx={{ '& option': { color: 'gray.800', background: 'white' }, '_dark': { '& option': { color: 'white', background: 'gray.700' } } }}>\n            {(availableLangs || []).map((lng) => (<option key={lng} value={lng}>{getLabel(lng)}</option>))}\n          </Select>\n        </Box>\n      </Flex>\n      <Center flexGrow={1} position=\"relative\" zIndex={5} flexDirection=\"column\" px={4} py={8} mt={{ base: '80px', md: '100px' }}>\n        <Heading as=\"h1\" size={{ base: 'xl', md: '3xl' }} fontWeight=\"bold\" textAlign=\"center\" color={heroTextColor} letterSpacing=\"tight\">\n          <Text as=\"span\" color=\"submitRed.300\">{t('login:heroHighlight1')}</Text> {t('login:heroText1')}\n          <br />\n          <Text as=\"span\" color=\"brand.300\">{t('login:heroHighlight2')}</Text> {t('login:heroText2')}\n        </Heading>\n        <Text fontSize={{ base: 'md', md: 'xl' }} color={heroSubTextColor} mt={5} mb={10} textAlign=\"center\" maxW=\"container.md\">\n          {t('login:heroSubText')}\n        </Text>\n        <Box maxW=\"md\" w=\"full\" bg={boxBgColor} p={8} borderRadius=\"lg\" boxShadow=\"xl\" zIndex=\"1\">\n          <VStack spacing={6}>\n            <Heading as=\"h2\" size=\"lg\" fontWeight=\"semibold\" color=\"gray.100\">{t('login:signInTitle')}</Heading>\n            { showLocalApiLoginForm ? (\n              <>\n                <CustomLoginForm />\n                {enableSsoLogin && <Button variant=\"link\" color={linkColor} onClick={() => setShowLocalApiLoginForm(false)}>{t('login:backToSSO')}</Button>}\n              </>\n            ) : (\n              <>\n                {enableSsoLogin && <Text fontSize=\"md\" color={heroSubTextColor}>{t('login:ssoDescription')}</Text>}\n                {enableSsoLogin && cloudAuthUrl && (\n                  <Button as=\"a\" href={cloudAuthUrl} colorScheme=\"blue\" width=\"full\" size=\"lg\" leftIcon={<Icon as={FaCloud} />}>{t('login:loginWithCloud')}</Button>\n                )}\n                {enableSsoLogin && deAuthUrl && (\n                  <Button as=\"a\" href={deAuthUrl} colorScheme=\"red\" width=\"full\" size=\"lg\" leftIcon={<Icon as={FaServer} />}>{t('login:loginWithDe')}</Button>\n                )}\n                {enableSsoLogin && localSsoAuthUrl && (\n                  <Button as=\"a\" href={localSsoAuthUrl} colorScheme=\"purple\" width=\"full\" size=\"lg\" leftIcon={<Icon as={FaLaptopCode} />}>{t('login:loginWithSmarttasksLocalSso')}</Button>\n                )}\n                {enableSsoLogin && enableLocalApiLogin && (\n                  <>\n                    <Divider borderColor=\"gray.600\" />\n                    <Button variant=\"outline\" colorScheme=\"gray\" width=\"full\" onClick={() => setShowLocalApiLoginForm(true)}>{t('login:loginWithUsernamePassword')}</Button>\n                  </>\n                )}\n                {!enableSsoLogin && enableLocalApiLogin && <CustomLoginForm />}\n              </>\n            )}\n            {!enableSsoLogin && !enableLocalApiLogin && (\n              <Text color=\"red.300\">{t('login:noLoginMethodsEnabled')}</Text>\n            )}\n             <NextLink href=\"/register\" passHref>\n                <ChakraLink color={linkColor} fontSize=\"sm\" mt={4}>{t('login:noAccountPrompt')} {t('login:createAccount')}</ChakraLink>\n             </NextLink>\n             <NextLink href=\"/forgot-password\" passHref>\n                <ChakraLink color={linkColor} fontSize=\"sm\">{t('login:forgotPasswordLink')}</ChakraLink>\n             </NextLink>\n          </VStack>\n        </Box>\n      </Center>\n    </Flex>\n  );\n}\n"
    }
  ]
}
```

-----

### **3. Update an Existing File (Unified Diff Patch)**

Use this format when you need to make precise, line-by-line changes to an existing file. This is highly recommended for small, targeted modifications as it's more compact and leverages Git's native diff application.

  * **`modification_type`**: Must be `"update"`.
  * **`diff_content`**: Must contain the complete unified diff string. Ensure paths (`--- a/path` and `+++ b/path`) within the diff accurately reflect the file's location relative to the project's root directory (or the `frontend` directory if the patch applies only to that sub-project).
  * **`new_code`**: **DO NOT** include this field when providing `diff_content`. It will be ignored if `diff_content` is present.

**Example: `UPDATE_UNIFIED_DIFF_EXAMPLE.json`**

```json
{
  "patch_id": "BUGFIX-0011-login-form-spacing-fix",
  "description": "Adjusts vertical spacing in the login form to improve visual alignment between form elements.",
  "created_at": "2025-06-25T15:10:00Z",
  "changes": [
    {
      "file": "src/pages/login/index.jsx",
      "language": "javascript",
      "modification_type": "update",
      "diff_content": "--- a/src/pages/login/index.jsx\t2025-06-25 10:30:00.000000000 +0000\n+++ b/src/pages/login/index.jsx\t2025-06-25 10:35:00.000000000 +0000\n@@ -53,7 +53,7 @@\n     return (\n         <form onSubmit={handleSubmit} style={{ width: '100%' }}>\n             <VStack spacing={4}>\n-                <Text fontSize=\"md\" color={useColorModeValue('gray.300', 'gray.300')}>\n+                <Text fontSize=\"md\" color={useColorModeValue('gray.300', 'gray.300')} mb={2}>\n                     {t('login:localApiDescription')}\n                 </Text>\n                 <FormControl id=\"username\" isRequired>\n@@ -87,7 +87,7 @@\n                             autoComplete=\"current-password\"\n                         />\n                         <InputRightElement>\n-                            <IconButton\n+                            <IconButton size=\"sm\" // Reduced size for better fit\n                                 icon={showPassword ? <ViewOffIcon /> : <ViewIcon />}\n                                 onClick={() => setShowPassword(!showPassword)}\n                                 variant=\"ghost\"\n"
    }
  ]
}
```

-----

### **4. Delete an Existing File**

Use this format when a file needs to be completely removed from the codebase.

  * **`modification_type`**: Must be `"delete"`.
  * **`new_code`**: **DO NOT** include this field.
  * **`diff_content`**: **DO NOT** include this field.

**Example: `FILE_DELETE_EXAMPLE.json`**

```json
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
```

-----
