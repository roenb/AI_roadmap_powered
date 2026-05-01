import React from 'react';
import { Flex, Heading, Button, Menu, MenuButton, MenuList, MenuItem, HStack, Link } from '@chakra-ui/react';
import { useTranslation } from 'next-i18next';
import { FaGlobe, FaChevronDown } from 'react-icons/fa';

const PublicHeader = () => {
  const { i18n } = useTranslation();
  const languages = [
    { code: 'en', label: 'English' },
    { code: 'de', label: 'Deutsch' },
    { code: 'es', label: 'Español' },
    { code: 'fr', label: 'Français' },
    { code: 'vi', label: 'Tiếng Việt' }
  ];

  return (
    <Flex px={8} py={4} align="center" justify="space-between" bg="transparent" borderBottom="1px solid" borderColor="whiteAlpha.200" position="sticky" top={0} zIndex={1000}>
      <Heading size="md" letterSpacing="4px" className="font-burst" color="white">DEPLOYSMART.AI</Heading>
      
      <HStack spacing={8}>
        <HStack spacing={6} display={{ base: 'none', md: 'flex' }}>
          <Link href="#story" fontSize="xs" fontWeight="bold">STORYLINE</Link>
          <Link href="#mechanics" fontSize="xs" fontWeight="bold">IAIso FRAMEWORK</Link>
        </HStack>

        <Menu>
          <MenuButton as={Button} variant="ghost" size="sm" leftIcon={<FaGlobe />} rightIcon={<FaChevronDown />} color="white" _hover={{ color: '#00F2FF', bg: 'transparent' }}>
            {languages.find(l => l.code === i18n.language)?.label || 'Language'}
          </MenuButton>
          <MenuList bg="#020408" borderColor="whiteAlpha.300">
            {languages.map(l => (
              <MenuItem key={l.code} onClick={() => i18n.changeLanguage(l.code)} bg="transparent" color="white" _hover={{ bg: 'whiteAlpha.200', color: '#00F2FF' }}>{l.label}</MenuItem>
            ))}
          </MenuList>
        </Menu>
        <Button variant="outline" borderColor="#00F2FF" color="#00F2FF" size="sm" px={6}>SYSTEM ACCESS</Button>
      </HStack>
    </Flex>
  );
};

export default PublicHeader;