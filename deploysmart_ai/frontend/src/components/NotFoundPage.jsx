import React, { useEffect, useState } from "react";
import {
  Box,
  Heading,
  Text,
  Button,
  VStack,
  Center,
  Icon,
  useColorModeValue,
} from "@chakra-ui/react";
import { useRouter } from "next/router";
import NextLink from "next/link";
import { MdErrorOutline } from "react-icons/md";

const NotFoundPage = ({ title, message, redirectPath, buttonText }) => {
  const router = useRouter();
  const [countdown, setCountdown] = useState(5);
  const boxBg = useColorModeValue("white", "gray.700");

  useEffect(() => {
    const timer = setInterval(() => {
      setCountdown((prev) => {
        if (prev === 1) {
          clearInterval(timer);
          router.replace(redirectPath);
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, [router, redirectPath]);

  return (
    <Center minH="100vh" position="relative" zIndex={5} p={4}>
      <Box
        p={10}
        bg={boxBg}
        borderRadius="lg"
        boxShadow="xl"
        textAlign="center"
        maxW="lg"
      >
        <Icon as={MdErrorOutline} w={16} h={16} color="red.500" mb={4} />
        <Heading as="h1" size="xl" mb={4}>
          {title}
        </Heading>
        <Text fontSize="lg" mb={6} color="gray.600">
          {message}
        </Text>
        <Text mb={6} color="gray.500">
          Redirecting to{" "}
          <NextLink href={redirectPath} passHref legacyBehavior>
            <Button variant="link" colorScheme="blue">
              {buttonText}
            </Button>
          </NextLink>{" "}
          in {countdown} seconds...
        </Text>
        <NextLink href={redirectPath} passHref legacyBehavior>
          <Button colorScheme="red" size="lg">
            {buttonText}
          </Button>
        </NextLink>
      </Box>
    </Center>
  );
};

export default NotFoundPage;
