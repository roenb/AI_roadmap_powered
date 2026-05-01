import React from 'react';
import { Box, Flex, HStack, Text, Button, Menu, MenuButton, MenuList, MenuItem, Divider, Avatar } from '@chakra-ui/react';
import { useRouter } from 'next/router';
import { useTranslation } from 'next-i18next';
import { useUserProfile } from '../context/UserProfileContext';
import { FaGlobe, FaSignOutAlt, FaUserCog, FaChartBar } from 'react-icons/fa';

const MainLayout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { profile, logout } = useUserProfile() as any;
  const router = useRouter();
  const { i18n } = useTranslation('common');

  const changeLanguage = (lng: string) => {
    if (i18n?.changeLanguage) i18n.changeLanguage(lng);
    router.push(router.pathname, router.asPath, { locale: lng });
  };

  const displayName = profile?.user?.username || profile?.name || 'ARCHITECT';

  return (
    <Box minH="100vh" bg="#020408">
      <Flex as="nav" align="center" justify="space-between" wrap="wrap" padding="1rem 2rem" bg="rgba(2, 4, 8, 0.98)" backdropFilter="blur(20px)" borderBottom="1px solid" borderColor="whiteAlpha.100" position="fixed" top={0} w="full" zIndex={1500}>
        <HStack spacing={10} cursor="pointer" onClick={() => router.push('/')}>
          <Text fontSize="2xl" fontWeight="900" letterSpacing="4px" className="font-burst">IAIso</Text>
        </HStack>

        <HStack spacing={4}>
          <Menu>
            <MenuButton as={Button} variant="ghost" size="xs" leftIcon={<FaGlobe />} color="whiteAlpha.500">{i18n.language?.toUpperCase() || 'EN'}</MenuButton>
            <MenuList bg="#050505" borderColor="whiteAlpha.300" color="white">
              <MenuItem bg="transparent" onClick={() => changeLanguage('en')}>English</MenuItem>
              <MenuItem bg="transparent" onClick={() => changeLanguage('de')}>Deutsch</MenuItem>
              <MenuItem bg="transparent" onClick={() => changeLanguage('es')}>Español</MenuItem>
              <MenuItem bg="transparent" onClick={() => changeLanguage('fr')}>Français</MenuItem>
              <MenuItem bg="transparent" onClick={() => changeLanguage('vi')}>Tiếng Việt</MenuItem>
            </MenuList>
          </Menu>

          {profile ? (
            <Menu>
              <MenuButton as={Button} variant="outline" colorScheme="cyan" size="xs" leftIcon={<Avatar size="2xs" name={displayName} />} borderRadius="0">
                {displayName}
              </MenuButton>
              <MenuList bg="#050505" borderColor="cyan.900" zIndex={1600}>
                <MenuItem icon={<FaUserCog />} bg="transparent" onClick={() => router.push('/account')}>My Account</MenuItem>
                <MenuItem icon={<FaChartBar />} bg="transparent" onClick={() => router.push('/')}>Dashboard</MenuItem>
                <Divider my={2} borderColor="whiteAlpha.200" />
                <MenuItem icon={<FaSignOutAlt />} bg="transparent" onClick={logout}>Logout</MenuItem>
              </MenuList>
            </Menu>
          ) : (
            <Button size="xs" colorScheme="cyan" variant="solid" borderRadius="0" onClick={() => router.push('/auth/login')}>LOGIN</Button>
          )}
        </HStack>
      </Flex>
      <Box pt="80px">{children}</Box>
    </Box>
  );
};
export default MainLayout;