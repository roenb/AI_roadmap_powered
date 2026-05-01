import React from "react";
import {
  Box,
  Container,
  Heading,
  Text,
  VStack,
  Divider,
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
} from "@chakra-ui/react";
import { HeaderNavigation } from "../../components/layout/HeaderNavigation";

interface KnowledgePageProps {
  title: string;
  subtitle?: string;
  content: React.ReactNode;
  lastUpdated: string;
}

/**
 * KnowledgeBaseTemplate provides a clean, CMS-style layout for deep-dive content.
 * Designed to offload users from the main story without losing brand consistency.
 */
export const KnowledgeBaseTemplate: React.FC<KnowledgePageProps> = ({
  title,
  subtitle,
  content,
  lastUpdated,
}) => {
  return (
    <Box minH="100vh" bg="brand.darkNavy">
      <HeaderNavigation />
      <Container maxW="container.md" py="12">
        <Breadcrumb fontSize="xs" color="gray.500" mb="8">
          <BreadcrumbItem>
            <BreadcrumbLink href="/">Forecast</BreadcrumbLink>
          </BreadcrumbItem>
          <BreadcrumbItem isCurrentPage>
            <BreadcrumbLink href="#">Knowledge</BreadcrumbLink>
          </BreadcrumbItem>
        </Breadcrumb>

        <VStack align="stretch" spacing="6">
          <Box>
            <Heading as="h1" size="2xl" mb="4" color="whiteAlpha.900">
              {title}
            </Heading>
            {subtitle && (
              <Text fontSize="xl" color="gray.400">
                {subtitle}
              </Text>
            )}
          </Box>

          <Text fontSize="xs" color="gray.600">
            Last Verified: {lastUpdated}
          </Text>
          <Divider borderColor="whiteAlpha.200" />

          <Box className="cms-content" color="whiteAlpha.800" lineHeight="tall">
            {content}
          </Box>
        </VStack>
      </Container>
    </Box>
  );
};
