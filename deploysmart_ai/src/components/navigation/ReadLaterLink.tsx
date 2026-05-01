import React from "";
import { Link, Icon, HStack, Text } from "@chakra-ui/react";
import { ExternalLinkIcon } from "@chakra-ui/icons";

interface ReadLaterProps {
  href: string;
  label: string;
}

/**
 * ReadLaterLink opens deep-dive knowledge pages in background tabs.
 * Prevents journey abandonment while developing lead context.
 */
export const ReadLaterLink: React.FC<ReadLaterProps> = ({ href, label }) => {
  return (
    <Link
      href={href}
      isExternal
      _hover={{ textDecoration: "none" }}
      role="group"
    >
      <HStack
        spacing="1"
        color="gray.500"
        _groupHover={{ color: "brand.blue" }}
        transition="color 0.2s"
      >
        <Text fontSize="xs" fontWeight="bold" textTransform="uppercase">
          Read Later: {label}
        </Text>
        <Icon as={ExternalLinkIcon} boxSize="3" />
      </HStack>
    </Link>
  );
};
