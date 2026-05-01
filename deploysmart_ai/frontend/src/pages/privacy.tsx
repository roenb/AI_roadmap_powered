import React from 'react';
import { Box, Container, Heading, Text, VStack, Breadcrumb, BreadcrumbItem, BreadcrumbLink } from '@chakra-ui/react';
import { useTranslation } from 'next-i18next';
import { serverSideTranslations } from 'next-i18next/serverSideTranslations';
import PublicHeader from '../components/Layout/PublicHeader';
import ParticlesBackground from '../components/ParticlesBackground';

export default function PrivacyPolicy() {
  const { t } = useTranslation('common');

  return (
    <Box bg="black" minH="100vh" color="white" position="relative">
      <ParticlesBackground />
      <PublicHeader />
      
      <Container maxW="container.md" pt={32} pb={20}>
        <VStack spacing={8} align="start">
          <Breadcrumb fontSize="sm" color="gray.500">
            <BreadcrumbItem>
              <BreadcrumbLink href="/">Home</BreadcrumbLink>
            </BreadcrumbItem>
            <BreadcrumbItem isCurrentPage>
              <BreadcrumbLink color="cyan.400">Privacy</BreadcrumbLink>
            </BreadcrumbItem>
          </Breadcrumb>

          <Heading size="2xl" bgGradient="linear(to-r, white, cyan.400)" bgClip="text">
            Privacy & Neural Integrity
          </Heading>

          <Box p={8} bg="whiteAlpha.50" borderRadius="xl" w="full" border="1px solid" borderColor="whiteAlpha.200">
            <Text color="gray.300" whiteSpace="pre-line" lineHeight="tall">
              {/* FIXED: Corrected multi-line string syntax using backticks */}
              {t('privacy.content', `1. Data Collection
We prioritize local processing. Minimal telemetry is collected to improve the VOS environment stability.

2. AGI Magnification & Backpropagation
By default, this system utilizes backpropagation algorithms to magnify model performance (AGI Magnification). This process occurs primarily on your local compute via the Pipeline Architect. You may opt-out by setting NEXT_PUBLIC_BACKPROP_ENABLED=false in your environment configuration.

3. Neural Vectors
Your professional profile data is vectorized locally. These vectors remain in your Local Data Lake unless explicit synchronization to the AI Pod is initiated by the user.

4. Transparency
We maintain an intellectual honesty policy regarding AI capabilities and data usage.`)}
            </Text>
          </Box>
        </VStack>
      </Container>
    </Box>
  );
}

export async function getStaticProps({ locale }: any) {
  return {
    props: {
      ...(await serverSideTranslations(locale, ['common', 'nav'])),
    },
  };
}