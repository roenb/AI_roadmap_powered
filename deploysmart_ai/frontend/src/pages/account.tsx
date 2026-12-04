import React from 'react';
import { Box, VStack, Heading, Text, SimpleGrid, Icon, Badge } from '@chakra-ui/react';
import { FaCrown, FaIdCard } from 'react-icons/fa';
import MainLayout from '../components/Layout/MainLayout';
import { useUserProfile } from '../components/context/UserProfileContext';
import { useTranslation } from 'next-i18next';
import { serverSideTranslations } from 'next-i18next/serverSideTranslations';

export default function AccountPage() {
  const { profile } = useUserProfile() as any;
  const { t } = useTranslation(['account', 'common']);

  return (
    <MainLayout>
      <Box maxW="container.md" mx="auto" py={10} px={6}>
        <VStack spacing={8} align="stretch">
          <Box bg="rgba(255, 255, 255, 0.05)" backdropFilter="blur(12px)" p={8} borderRadius="2xl" border="1px solid" borderColor="whiteAlpha.200">
            <VStack spacing={4} align="center">
              <Icon as={FaIdCard} w={10} h={10} color="cyan.400" />
              <VStack spacing={1}>
                <Heading size="md">{profile?.name || "Architect"}</Heading>
                <Text color="whiteAlpha.600">{profile?.email || "guest@deploysmart.ai"}</Text>
              </VStack>
              <Badge colorScheme="purple" px={3} py={1} borderRadius="full">
                PRO SUBSCRIPTION
              </Badge>
            </VStack>
          </Box>

          <SimpleGrid columns={{ base: 1, md: 2 }} spacing={6}>
            <Box p={6} bg="whiteAlpha.50" borderRadius="xl" border="1px solid" borderColor="whiteAlpha.100">
              <Heading size="xs" mb={2} color="cyan.400">DATA SYNC STATUS</Heading>
              <Text fontSize="sm">LinkedIn History: {profile?.rawHistory ? "Active" : "Pending"}</Text>
            </Box>
            <Box p={6} bg="whiteAlpha.50" borderRadius="xl" border="1px solid" borderColor="whiteAlpha.100">
              <Heading size="xs" mb={2} color="cyan.400">SYSTEM ACCESS</Heading>
              <Text fontSize="sm">Tier Level: 4 (Neural Auditor)</Text>
            </Box>
          </SimpleGrid>
        </VStack>
      </Box>
    </MainLayout>
  );
}

export async function getStaticProps({ locale }: any) {
  return {
    props: {
      ...(await serverSideTranslations(locale, ['common', 'account', 'framework'])),
    },
  };
}