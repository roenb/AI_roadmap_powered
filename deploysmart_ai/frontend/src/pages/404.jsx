import React from 'react';
import { Box, Heading, Text, Button, VStack } from '@chakra-ui/react';
import { useRouter } from 'next/router';
import { useTranslation } from 'next-i18next';
import { serverSideTranslations } from 'next-i18next/serverSideTranslations';
import { FaHome } from 'react-icons/fa';

export default function Custom404() {
  const router = useRouter();
  const { t } = useTranslation('common');

  return (
    <Box h="100vh" w="full" bg="black" color="white" display="flex" alignItems="center" justifyContent="center">
      <VStack spacing={6}>
        <Heading size="4xl" bgGradient="linear(to-r, cyan.400, purple.500)" bgClip="text">404</Heading>
        <Text fontSize="xl" color="gray.400">{t('errors.page_not_found', 'Page Not Found')}</Text>
        <Button 
            leftIcon={<FaHome />} 
            colorScheme="cyan" 
            variant="outline" 
            onClick={() => router.push('/')}
        >
            {t('navigation.home', 'Return Home')}
        </Button>
      </VStack>
    </Box>
  );
}

export async function getStaticProps({ locale }) {
  return {
    props: {
      // [FIX] Default to 'en' if locale is undefined to prevent crash
      ...(await serverSideTranslations(locale || 'en', ['common'])),
    },
  };
}