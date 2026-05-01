import React from 'react';
import { Box, Container, Heading, Text, VStack, Breadcrumb, BreadcrumbItem, BreadcrumbLink } from '@chakra-ui/react';
import { useTranslation } from 'next-i18next';
import { serverSideTranslations } from 'next-i18next/serverSideTranslations';
import PublicHeader from '../components/Layout/PublicHeader';
import ParticlesBackground from '../components/ParticlesBackground';

export default function TermsOfService() {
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
              <BreadcrumbLink color="cyan.400">Terms</BreadcrumbLink>
            </BreadcrumbItem>
          </Breadcrumb>

          <Heading size="2xl" bgGradient="linear(to-r, white, cyan.400)" bgClip="text">
            Terms of Service
          </Heading>

          <Box p={8} bg="whiteAlpha.50" borderRadius="xl" w="full" border="1px solid" borderColor="whiteAlpha.200">
            <Text color="gray.300" whiteSpace="pre-line" lineHeight="tall">
              {/* FIXED: Replaced single quotes with backticks for multi-line string */}
              {t('terms.content', `1. Acceptance of Protocol
By initializing the Neural Link, you agree to these terms including the autonomous data fabric interactions.

2. AGI Magnification & Compute Usage
This system utilizes Backpropagation by default to achieve AGI Magnification. You acknowledge that this process utilizes local hardware resources to enhance model response quality and structural integrity of the local data lake. This can be toggled via local environment settings (NEXT_PUBLIC_BACKPROP_ENABLED=false).

3. Intellectual Integrity
You agree not to reverse engineer the proprietary magnification algorithms or the Pipeline Architect logic used within the VOS environment.

4. Limitation of Liability
Simulations provided are for forecasting purposes. We are not responsible for decisions made based on the Agentic Evolution projections.`)}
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